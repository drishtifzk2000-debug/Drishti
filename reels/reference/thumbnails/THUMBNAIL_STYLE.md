# YouTube thumbnail style (use for every thumbnail)

Reference examples: `ref_thumb_1.jpg` … `ref_thumb_5.jpg` in this folder.
Working template: `videos/youtube_expansion_full/thumbnail.py`.

## Layout (1280×720)
- **Headline at the top**, 2–4 words, huge, mixed case, in a heavy geometric sans (Poppins ExtraBold).
  - Most words are **white** with a soft drop shadow and no outline.
  - **One key word or number sits in a solid red box** (#E51414) with white text, e.g. "A Drop", "21 Days", "Medicines", "101%", "Ranked!".
- **The speaker is big and close-up**, cut out from the background. The face is sharp, looking at the camera and takes up about ⅓–½ of the frame height.
  - Place the speaker centre or right of centre.
  - Text may touch the hair but **never covers the face**.
- **One real prop** is held in the hand or placed beside the speaker. Use a real photo object, not cartoon emoji, e.g. the ghee jar, the ginger, the supplements.
- **A dashed white curved arrow** goes from the red box to the prop (optional, used when there is a prop).
- **Background:** dark charcoal or textured studio, with a **red glow** (usually top-right) and a vignette. There's a subtle rim light on the person, never a coloured halo.
- **High contrast:** punchy clarity and sharpening on the face, warm skin.
- **Keep the bottom-right corner free**, because YouTube puts the video length there.
- Keep it minimal. No extra badges, emoji stickers or borders.

## House rules still apply
- Use a real frame of the speaker.
- Don't invent claims, numbers or results.
- Blur any student names or faces unless the family has agreed to be shown.

## Process
1. Pick an expressive still of the speaker, ideally one where she is holding a real prop from the video.
   - The camera is mirrored, so `hflip` the still if text on the prop reads backwards.
2. Cut her out with the selfie segmenter (`seg.tflite`). Add bright pixels inside the prop's box to the mask so the prop is kept.
3. Grade the cut-out: clarity, contrast and warmth. Scale it about 1.5–1.7× so the face is big, then re-sharpen.
4. Add the charcoal background, red glow, vignette and soft rim light.
5. Add the headline: white words plus one red box, then the dashed arrow to the prop.
