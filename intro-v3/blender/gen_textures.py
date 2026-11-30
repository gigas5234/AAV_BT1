"""Draw the banner emblem (gold border + crown) as an RGBA texture (alpha = gold)."""
import cv2, numpy as np, os
H, W = 1536, 512
a = np.zeros((H, W), np.uint8)
# border: double gold band around the field (bottom follows the swallowtail notch)
def band(m, inset, th):
    pts = np.array([[inset, inset], [W - inset, inset], [W - inset, H - inset], [W // 2, int(H * 0.8) - inset],
                    [inset, H - inset]], np.int32)
    cv2.polylines(m, [pts], True, 255, th, cv2.LINE_AA)
band(a, 26, 16)
band(a, 58, 5)
# crown emblem
cx, cy, s = W // 2, int(H * 0.36), 1.0
crown = np.array([[-150, 90], [150, 90], [170, -60], [85, 10], [0, -110], [-85, 10], [-170, -60]], np.float32)
crown = (crown * s + [cx, cy]).astype(np.int32)
cv2.fillPoly(a, [crown], 255, cv2.LINE_AA)
cv2.rectangle(a, (cx - 160, cy + 105), (cx + 160, cy + 150), 255, -1, cv2.LINE_AA)
for x, y in ((-170, -75), (0, -130), (170, -75)):
    cv2.circle(a, (cx + x, cy + y), 22, 255, -1, cv2.LINE_AA)
# a small 'jewel' cut-outs
for x in (-90, 0, 90):
    cv2.circle(a, (cx + x, cy + 127), 11, 0, -1, cv2.LINE_AA)
# star / dots below
for i, y in enumerate((cy + 330, cy + 420, cy + 510)):
    cv2.circle(a, (cx, y), 18 - 3 * i, 255, -1, cv2.LINE_AA)
rgba = np.dstack([np.full_like(a, 40), np.full_like(a, 140), np.full_like(a, 210), a])
os.makedirs('tex', exist_ok=True)
cv2.imwrite('tex/banner_emblem.png', rgba)
print('ok')
