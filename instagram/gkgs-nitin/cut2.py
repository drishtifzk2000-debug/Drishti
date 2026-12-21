import cv2, numpy as np
im = cv2.imread('/root/.claude/uploads/d1dc6715-c305-5a4f-8f52-434015188548/75e46eae-image.jpg'); h, w = im.shape[:2]
mask = np.full((h, w), cv2.GC_BGD, np.uint8)
# probable foreground region around the person
pts = np.array([[330, 440], [400, 440], [410, 560], [470, 600], [500, 680], [510, 900], [505, 1280], [265, 1280], [270, 960], [220, 900], [225, 700], [260, 600], [300, 560], [295, 480]])
cv2.fillPoly(mask, [pts], cv2.GC_PR_FGD)
cv2.ellipse(mask, (348, 535), (30, 45), 0, 0, 360, cv2.GC_FGD, -1)   # face
cv2.ellipse(mask, (345, 470), (32, 16), 0, 0, 360, cv2.GC_FGD, -1)   # cap
cv2.rectangle(mask, (290, 640), (460, 880), cv2.GC_FGD, -1)        # sweater
cv2.rectangle(mask, (300, 920), (470, 1270), cv2.GC_FGD, -1)        # trousers
cv2.fillPoly(mask, [np.array([[372, 1005], [402, 1005], [425, 1280], [350, 1280]])], cv2.GC_BGD)
bg = np.zeros((1, 65), np.float64); fg = np.zeros((1, 65), np.float64)
cv2.grabCut(im, mask, None, bg, fg, 10, cv2.GC_INIT_WITH_MASK)
m = np.where((mask == 1) | (mask == 3), 255, 0).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats((m > 127).astype(np.uint8)); big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); m = np.where(lab == big, 255, 0).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); m = cv2.GaussianBlur(m, (5, 5), 0)
rgba = cv2.cvtColor(im, cv2.COLOR_BGR2BGRA); rgba[:, :, 3] = m; cv2.imwrite('cut2.png', rgba)
prev = im.copy(); prev[m < 128] = (0, 200, 0); cv2.imwrite('prev2.jpg', prev[400:1280, 150:600])
