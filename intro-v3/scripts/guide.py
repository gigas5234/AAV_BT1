"""Overlay the landing-page Start button safe area on a frame (review aid)."""
import sys, cv2, numpy as np
src, dst = sys.argv[1], sys.argv[2]
im = cv2.imread(src)
h, w = im.shape[:2]
ov = im.copy()
cv2.rectangle(ov, (int(w * 0.13), int(h * 0.79)), (int(w * 0.87), int(h * 0.86)), (40, 170, 230), -1)
g = np.linspace(0, 1, int(h * 0.4))[:, None, None]
im = cv2.addWeighted(ov, 0.45, im, 0.55, 0)
im[h - len(g):] = (im[h - len(g):] * (1 - 0.55 * g[::-1] ** 1.5)).astype(np.uint8)
cv2.imwrite(dst, im)
