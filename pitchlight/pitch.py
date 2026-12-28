"""Find where a video frame sits on the pitch.

A model gives a first guess from landmarks. The guess is then adjusted until the
drawn pitch falls on the white lines of the picture. Coordinates are metres:
x along the length (0 to 105), y across the width (0 is the far touchline).
"""
import cv2
import numpy as np
from scipy.optimize import least_squares

LENGTH, WIDTH = 105.0, 68.0
BOX, BOX_WIDTH, SMALL, SMALL_WIDTH, SPOT, CIRCLE = 16.5, 40.32, 5.5, 18.32, 11.0, 9.15
MIDDLE = WIDTH / 2


def _landmarks():
    """The 32 points of the landmark model, in its order."""
    a, b = MIDDLE - BOX_WIDTH / 2, MIDDLE - SMALL_WIDTH / 2
    c, d = MIDDLE + SMALL_WIDTH / 2, MIDDLE + BOX_WIDTH / 2
    half = LENGTH / 2
    left = [(0, 0), (0, a), (0, b), (0, c), (0, d), (0, WIDTH), (SMALL, b), (SMALL, c), (SPOT, MIDDLE),
            (BOX, a), (BOX, b), (BOX, c), (BOX, d)]
    centre = [(half, 0), (half, MIDDLE - CIRCLE), (half, MIDDLE + CIRCLE), (half, WIDTH)]
    right = [(LENGTH - BOX, a), (LENGTH - BOX, b), (LENGTH - BOX, c), (LENGTH - BOX, d),
             (LENGTH - SPOT, MIDDLE), (LENGTH - SMALL, b), (LENGTH - SMALL, c),
             (LENGTH, 0), (LENGTH, a), (LENGTH, b), (LENGTH, c), (LENGTH, d), (LENGTH, WIDTH)]
    return np.float32(left + centre + right + [(half - CIRCLE, MIDDLE), (half + CIRCLE, MIDDLE)])


def _line_points(step=0.5):
    """Points every `step` metres along all the pitch markings."""
    half = LENGTH / 2
    paths = [[(0, 0), (LENGTH, 0), (LENGTH, WIDTH), (0, WIDTH), (0, 0)], [(half, 0), (half, WIDTH)]]
    for goal, inward in ((0, 1), (LENGTH, -1)):
        for depth, width in ((BOX, BOX_WIDTH), (SMALL, SMALL_WIDTH)):
            top, bottom, edge = MIDDLE - width / 2, MIDDLE + width / 2, goal + inward * depth
            paths.append([(goal, top), (edge, top), (edge, bottom), (goal, bottom)])
    points = []
    for path in paths:
        for start, end in zip(path, path[1:]):
            start, end = np.array(start, float), np.array(end, float)
            count = int(np.linalg.norm(end - start) / step) + 1
            points.append(start + (end - start) * np.linspace(0, 1, count)[:, None])
    angles = np.linspace(0, 2 * np.pi, int(2 * np.pi * CIRCLE / step))
    points.append(np.c_[half + CIRCLE * np.cos(angles), MIDDLE + CIRCLE * np.sin(angles)])
    reach = np.arccos((BOX - SPOT) / CIRCLE)  # the arcs outside the boxes
    angles = np.linspace(-reach, reach, 30)
    for spot, inward in ((SPOT, 1), (LENGTH - SPOT, -1)):
        points.append(np.c_[spot + inward * CIRCLE * np.cos(angles), MIDDLE + CIRCLE * np.sin(angles)])
    return np.vstack(points)


LANDMARKS = _landmarks()
LINES = _line_points()


def grass(image):
    return cv2.inRange(cv2.cvtColor(image, cv2.COLOR_BGR2HSV), (30, 40, 30), (90, 255, 255))


def to_pitch(homography, points):
    return cv2.perspectiveTransform(np.float32([points]), homography)[0]


def _line_distance(image):
    """Distance of each pixel to the nearest white line, and the pitch area."""
    area = cv2.morphologyEx(grass(image), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    area = cv2.erode(area, np.ones((9, 9), np.uint8))
    bright = cv2.morphologyEx(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), cv2.MORPH_TOPHAT, np.ones((11, 11), np.uint8))
    white = ((bright > 18) & (area > 0)).astype(np.uint8)
    return cv2.distanceTransform(1 - white, cv2.DIST_L2, 3), area


def _visible(homography, area):
    """Marking points that appear on the grass, in metres and in pixels."""
    height, width = area.shape
    centre = to_pitch(homography, [(width / 2, height * 0.7)])[0]
    inverse = np.linalg.inv(homography)
    projected = np.c_[LINES, np.ones(len(LINES))] @ inverse.T
    facing = projected[:, 2] * (np.append(centre, 1) @ inverse.T)[2] > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        pixels = projected[:, :2] / projected[:, 2:]
    inside = (facing & (pixels[:, 0] >= 0) & (pixels[:, 0] < width - 1)
              & (pixels[:, 1] >= 0) & (pixels[:, 1] < height - 1))
    metres, pixels = LINES[inside], pixels[inside]
    on_grass = area[pixels[:, 1].astype(int), pixels[:, 0].astype(int)] > 0
    return metres[on_grass], pixels[on_grass]


def line_match(homography, distance, area, tolerance=5):
    """Share of the visible markings that fall on a white line."""
    _, pixels = _visible(homography, area)
    if len(pixels) < 40:
        return 0.0
    return float((distance[pixels[:, 1].astype(int), pixels[:, 0].astype(int)] <= tolerance).mean())


def refine(homography, distance, area):
    """Move the pitch until its markings lie on the white lines."""
    metres, _ = _visible(homography, area)
    if len(metres) < 40:
        return homography
    height, width = area.shape
    corners = np.float32([[width * 0.1, height * 0.35], [width * 0.9, height * 0.35],
                          [width * 0.95, height * 0.75], [width * 0.05, height * 0.75]])
    world = to_pitch(homography, corners)

    def error(moved, cap):
        projection = cv2.getPerspectiveTransform(world, np.float32(moved.reshape(4, 2)))
        pixels = cv2.perspectiveTransform(np.float32([metres]), projection)[0]
        found = cv2.remap(distance, pixels[None, :, 0], pixels[None, :, 1], cv2.INTER_LINEAR, borderValue=cap)[0]
        return np.minimum(found, cap)

    moved = corners.ravel().astype(float)
    for cap in (60, 30, 12, 6):
        moved = least_squares(error, moved, args=(cap,), loss="soft_l1", f_scale=cap / 3,
                              diff_step=1e-3, max_nfev=200).x
    projection = cv2.getPerspectiveTransform(world, np.float32(moved.reshape(4, 2)))
    return np.linalg.inv(projection) if abs(np.linalg.det(projection)) > 1e-12 else homography


def calibrate(image, model):
    """(homography, line match) for a frame, or (None, 0) if the pitch is not found."""
    result = model.predict(image, imgsz=640, verbose=False)[0]
    if result.keypoints is None or len(result.boxes) == 0:
        return None, 0.0
    points = result.keypoints.xy[0].cpu().numpy()
    sure = (result.keypoints.conf[0].cpu().numpy() > 0.5) & (points > 1).all(axis=1)
    if sure.sum() < 4:
        return None, 0.0
    guess, _ = cv2.findHomography(np.float32(points[sure]), LANDMARKS[sure], cv2.RANSAC, 1.0)
    if guess is None or abs(np.linalg.det(guess)) < 1e-12:
        return None, 0.0
    distance, area = _line_distance(image)
    better = refine(guess, distance, area)
    return better, line_match(better, distance, area)
