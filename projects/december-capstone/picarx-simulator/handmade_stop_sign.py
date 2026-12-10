"""Recognize the classroom sign with optional local weights or image references.

Optional supplement to YOLO. No reference means disabled, not an error.
Reference files stay on the Pi outside Git. No motors or camera initialization.
"""
import os
from pathlib import Path


DEFAULT_REFERENCE = Path('/home/louie/.local/share/sparky/stop-sign/reference.jpg')
DEFAULT_MODEL = DEFAULT_REFERENCE.with_name('handmade-stop-sign.pt')


class HandmadeStopSign:
    def __init__(self, reference=None):
        self.path = Path(reference or os.environ.get('SPARKY_SIGN_REFERENCE', str(DEFAULT_REFERENCE)))
        self.source = 'reference'
        self.learned_model = None
        model_path = Path(os.environ.get('SPARKY_SIGN_MODEL', str(DEFAULT_MODEL)))
        if reference is None and model_path.is_file():
            from ultralytics import YOLO
            self.learned_model = YOLO(str(model_path))
            if set(self.learned_model.names.values()) != {'handmade stop sign'}:
                raise ValueError('Custom model must contain only the handmade stop sign class.')
            self.path = model_path
            self.source = 'custom model'
        self.enabled = self.path.is_file()
        self.last_inliers = 0
        self.last_score = 0.0
        self.last_matches = 0
        if not self.enabled:
            return
        if self.learned_model is not None:
            return
        import cv2
        self.cv = cv2
        self.contrast = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        self.orb = cv2.SIFT_create(nfeatures=600, contrastThreshold=0.02)
        self.references = []
        paths = [self.path]
        if reference is None:
            paths += sorted(self.path.parent.glob('reference-*.jpg'))[:5]
        for path in paths:
            image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
            if image is None:
                raise ValueError(f'Cannot read handmade sign reference: {path}')
            points, descriptors = self.orb.detectAndCompute(self.preprocess(image), None)
            if descriptors is None or len(points) < 20:
                raise ValueError(f'Reference needs at least 20 visual features: {path}')
            self.references.append((image, points, descriptors))
        self.image, self.points, self.descriptors = self.references[0]
        self.matcher = cv2.BFMatcher(cv2.NORM_L2)

    def preprocess(self, gray):
        return self.contrast.apply(self.cv.GaussianBlur(gray, (9, 9), 0))

    def detect(self, frame):
        """Return normalized sign box, or None. Match score is not probability."""
        self.last_inliers = 0
        self.last_score = 0.0
        self.last_matches = 0
        if not self.enabled:
            return None
        if self.learned_model is not None:
            result = self.learned_model.predict(frame, imgsz=320, conf=0.55,
                                                device='cpu', verbose=False)[0]
            boxes = result.boxes
            candidates = list(zip(boxes.conf.tolist(), boxes.xyxyn.tolist()))
            for confidence, box in sorted(candidates, reverse=True):
                left, top, right, bottom = box
                if 0 <= left < right <= 1 and 0 <= top < bottom <= 1:
                    if (right-left) * (bottom-top) >= 0.005:
                        self.last_score = confidence
                        return tuple(box)
            return None
        import numpy as np
        cv = self.cv
        gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
        points, descriptors = self.orb.detectAndCompute(self.preprocess(gray), None)
        if descriptors is None or len(points) < 20:
            return None
        for image, reference_points, reference_descriptors in self.references:
            box = self.match_reference(gray, points, descriptors, image, reference_points, reference_descriptors)
            if box is not None:
                return box
        return None

    def match_reference(self, gray, points, descriptors, image, reference_points, reference_descriptors):
        import numpy as np
        cv = self.cv
        pairs = self.matcher.knnMatch(reference_descriptors, descriptors, k=2)
        good = [pair[0] for pair in pairs if len(pair) == 2 and pair[0].distance < 0.75 * pair[1].distance]
        self.last_matches = len(good)
        if len(good) < 8:
            return None
        src = np.float32([reference_points[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        dst = np.float32([points[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
        transform, mask = cv.findHomography(src, dst, cv.RANSAC, 3.0)
        if transform is None or mask is None or not np.isfinite(transform).all():
            return None
        self.last_inliers = int(mask.sum())
        if self.last_inliers < 8 or self.last_inliers / len(good) < 0.65:
            return None
        h, w = image.shape
        inlier_points = src[mask.ravel().astype(bool)]
        if cv.contourArea(cv.convexHull(inlier_points)) < 0.12 * h * w:
            return None  # Reject a match concentrated on one background detail.
        corners = np.float32([[0, 0], [w-1, 0], [w-1, h-1], [0, h-1]]).reshape(-1, 1, 2)
        quad = cv.perspectiveTransform(corners, transform)
        if not np.isfinite(quad).all() or not cv.isContourConvex(quad):
            return None
        height, width = gray.shape
        area = abs(cv.contourArea(quad)) / (width * height)
        if not 0.005 <= area <= 0.85:
            return None
        x, y = quad[:, 0, 0], quad[:, 0, 1]
        if x.min() < 0 or y.min() < 0 or x.max() >= width or y.max() >= height:
            return None
        self.last_score = self.last_inliers / len(good)
        return (float(x.min()/width), float(y.min()/height),
                float(x.max()/width), float(y.max()/height))
