import cv2, numpy as np
im = cv2.imread('/root/.claude/uploads/d1dc6715-c305-5a4f-8f52-434015188548/46ce5ae1-image.jpg'); h, w = im.shape[:2]
mask = np.full((h, w), cv2.GC_PR_BGD, np.uint8)
mask[:, :120] = cv2.GC_BGD; mask[:150, :] = cv2.GC_BGD; mask[:, 1110:] = cv2.GC_BGD
mask[:, :150][:, :] = cv2.GC_BGD
# definite background: right side people area
mask[300:1100, 1000:] = cv2.GC_BGD
# probable foreground body region
pts = np.array([[175, 190], [640, 190], [650, 600], [900, 720], [1060, 1250], [1000, 1600], [150, 1600], [150, 1100], [200, 760], [380, 640], [350, 450]])
cv2.fillPoly(mask, [pts], cv2.GC_PR_FGD)
# definite foreground core: face, shirt
cv2.ellipse(mask, (510, 440), (110, 150), 0, 0, 360, cv2.GC_FGD, -1)
cv2.rectangle(mask, (300, 800), (900, 1500), cv2.GC_FGD, -1)
cv2.ellipse(mask, (400, 280), (200, 90), 0, 0, 360, cv2.GC_FGD, -1)
bg = np.zeros((1, 65), np.float64); fg = np.zeros((1, 65), np.float64)
sm = cv2.resize(im, (w // 2, h // 2)); msm = cv2.resize(mask, (w // 2, h // 2), interpolation=cv2.INTER_NEAREST)
cv2.grabCut(sm, msm, None, bg, fg, 8, cv2.GC_INIT_WITH_MASK)
m = np.where((msm == 1) | (msm == 3), 255, 0).astype(np.uint8)
m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
# keep largest component, smooth edge
n, lab, st, _ = cv2.connectedComponentsWithStats((m > 127).astype(np.uint8)); big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); m = np.where(lab == big, 255, 0).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)); m = cv2.GaussianBlur(m, (7, 7), 0)
rgba = cv2.cvtColor(im, cv2.COLOR_BGR2BGRA); rgba[:, :, 3] = m; cv2.imwrite('cut.png', rgba)
prev = im.copy(); prev[m < 128] = (0, 200, 0); cv2.imwrite('prev.jpg', cv2.resize(prev, (600, 800)))
