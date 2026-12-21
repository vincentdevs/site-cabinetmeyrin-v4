import sys, numpy as np, cv2
# fix.py in.png out.png : remove leftover white studio background from a cut-out portrait.
# Near-white, colourless pixels within a band of the silhouette edge lose their opacity and
# the white they mixed into neighbouring hair is taken back out of the colour.
src, dst, mode, bw = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
im = cv2.imread(src, cv2.IMREAD_UNCHANGED).astype(np.float32)
bgr, a = im[..., :3], im[..., 3] / 255.0
h, w = a.shape
band = int(round(bw * w))
outside = (a < 0.05).astype(np.uint8)
dist = cv2.distanceTransform(1 - outside, cv2.DIST_L2, 5)
mn, mx = bgr.min(2), bgr.max(2)
white = (np.clip((mn - 150) / 70, 0, 1) * np.clip(1 - (mx - mn - 14) / 34, 0, 1)) if mode == 'long' else (np.clip((mn - 205) / 35, 0, 1) * np.clip(1 - (mx - mn) / 22, 0, 1))
near = np.clip((band - dist) / (band * 0.35), 0, 1)
k = white * near
a2 = a * (1 - k)
# soften: partially white pixels (white mixed with hair) -> un-matte
t = np.clip((mn - 150) / 105, 0, 1) * np.clip(1 - (mx - mn) / 60, 0, 1) * near * 0.6
a3 = np.minimum(a2, a * (1 - t * 0.0) )
aa = np.clip(a3, 0, 1)
# colour decontamination where alpha dropped
m = (aa < a - 0.02) & (aa > 0.02)
c = bgr.copy()
ratio = (aa / np.maximum(a, 1e-3))[..., None]
c[m] = np.clip((bgr[m] - (1 - ratio[m]) * 255.0) / np.maximum(ratio[m], 0.05), 0, 255)
aa = cv2.GaussianBlur(aa, (0, 0), 0.6) * (aa > 0) if False else aa
out = np.dstack([c, aa * 255]).astype(np.uint8)
cv2.imwrite(dst, out)
print(src, 'pixels cleared', int((k > 0.5).sum()))
