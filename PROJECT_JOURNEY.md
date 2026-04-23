# Indic Street Sign Transliteration Project Journey

## 1. Original Problem

The hackathon problem statement asked for an app that can transliterate, not translate, street signs written in one Indian script into another Indian script.

Example use case:

- A person from Andhra Pradesh should be able to read Punjabi/Gurmukhi road signs.
- A pilgrim from Manipur should be able to read Malayalam signs in Thiruvananthapuram.
- The app should read the signboard text from an image and show the same sound/pronunciation in another script.

So the expected pipeline is:

```text
Image of signboard -> OCR text extraction -> script-to-script transliteration -> readable output
```

## 2. What We Tried From Scratch

### Step 1: Searched for existing open-source projects

We first looked for a project close to the problem statement so we could build faster instead of starting fully from zero.

The closest repository we found was:

```text
https://github.com/indic-ocr/chromeindic
```

This repo is a Chrome extension that works with Indic OCR/transliteration. It was useful because it showed the expected flow:

- Capture/select image text.
- Convert the image to a base64 data URL.
- Send it to an OCR service.
- Receive recognized text/transliteration.

Important learning:

```text
chromeindic is not the OCR model itself. It is mainly a client/wrapper around an OCR service.
```

### Step 2: Built a basic website

Since the repo was a Chrome extension and not a normal website, we built a separate basic web app on top of the same idea.

The website supports:

- Uploading an image.
- Pasting an image URL.
- Choosing source language/script.
- Choosing target language/script.
- Choosing preprocessing mode: normal, invert, binarize.
- Showing recognized text.
- Showing English transliteration.
- Showing target-script transliteration.
- Showing raw OCR/backend response.

Main project folder:

```text
C:\Users\lenovo\Desktop\San\Fun_Projects\indic-transliteration-web
```

Important files:

```text
server.js
ocr-pipeline.js
public/index.html
public/app.js
public/styles.css
scripts/batch-eval.js
```

### Step 3: Fixed the OCR service request format

At first, transliteration failed because the OCR service was not being called in the same way as the original Chrome extension.

The mistake:

```text
We were sending a normal image URL directly.
```

The original Chrome extension sends:

```text
canvas.toDataURL("image/png")
```

So we fixed the website/backend to convert images into data URLs/base64 before sending them into the OCR path.

### Step 4: Added a local fallback OCR pipeline

The old public OCR service was unreliable/unreachable from the environment.

So we added a local OCR fallback using:

```text
Tesseract.js
Indic traineddata files
Sanscript transliteration
```

This made the app functional even when the old public OCR host failed.

### Step 5: Created a 20-image batch test

To avoid guessing whether the app worked, we created a batch test script.

It tests 20 local sample images from:

```text
C:\Users\lenovo\Desktop\San\Fun_Projects\indian-scene-text-dataset\Images
```

The test compares:

```text
expected text vs recognized OCR text
```

using character-level similarity.

### Step 6: Added mock OCR testing

To verify the website pipeline independently from model quality, we added a mock OCR mode.

Mock mode simply echoes the expected text.

Result:

```text
20/20 exact
Average score: 1.00
```

This proved:

- Website request flow works.
- Backend API flow works.
- Result rendering works.
- Transliteration output panels work.
- Batch evaluation script works.

### Step 7: Tested real Tesseract OCR

Then we tested the real local Tesseract-based OCR backend.

Result:

```text
1/20 exact
Average score: 0.08
```

The only strong hit was the English sample.

This showed that the website was working, but the OCR quality for Indic scripts was weak.

### Step 8: Tried a stronger OCR backend

We replaced the default OCR path with a self-hosted stronger OCR backend using:

```text
stepfun-ai/GOT-OCR-2.0-hf
```

New backend file:

```text
scripts/got_ocr_backend.py
```

This backend exposes:

```text
GET /health
POST /recognize
```

The Node.js app starts this Python OCR backend automatically.

### Step 9: Tested GOT-OCR on the same 20 images

The stronger backend successfully loaded and ran.

Health result:

```text
backend: got-ocr
model: stepfun-ai/GOT-OCR-2.0-hf
device: cuda
status: ready
```

Real batch result:

```text
3/20 exact
Average score: 0.15
```

It improved slightly over Tesseract, but still failed on most Indic word crops.

## 3. Where We Lost

### Main loss: OCR model quality on Indic scripts

The biggest failure point is OCR, not transliteration.

The app pipeline works like this:

```text
Image -> OCR -> Transliteration
```

If OCR reads the text incorrectly, transliteration cannot fix it.

Example failure:

```text
Expected Malayalam: അകവൂർ
OCR returned: remeshoja
```

Once the OCR output is wrong, the transliteration step has no correct text to convert.

### Tesseract was too weak for the sample images

Tesseract worked for the English word sample, but struggled badly with Indic scripts.

Result:

```text
1/20 exact
Average score: 0.08
```

### GOT-OCR was stronger, but still not enough

GOT-OCR loaded and ran successfully, but it still mostly produced Latin-looking or incorrect outputs for Indic cropped word images.

Result:

```text
3/20 exact
Average score: 0.15
```

So the model was better than Tesseract, but still not reliable enough for this hackathon use case.

### Cropping was not the main issue for the test set

Many test images were already word-level crops around:

```text
200x50
```

Examples:

```text
Malayalam word crop: 200x50
Tamil word crop: 200x50
Telugu word crop: 200x50
Punjabi word crop: 200x50
Hindi word crop: 200x50
English word crop: 200x50
```

Because these were already cropped, the low score was not mainly caused by missing text detection or bad cropping.

Cropping would still matter for full street sign photos, but it does not explain the low score on these cropped samples.

### Dataset was hard, but not proven wrong

The dataset itself was not the main bug.

Why:

```text
Mock mode scored 20/20 using the same expected labels.
```

That means the labels/test flow were usable.

The problem was that the OCR models could not recognize the Indic text accurately.

### Hardware/memory was also a limitation

During deeper GOT-OCR patch/crop experiments, the GPU hit memory pressure.

This means:

- The model can run.
- But heavier OCR variants are not comfortable on the current machine.
- Larger patch-based OCR inference may fail or become unstable.

## 4. What We Achieved

### We built a working website

The project now has a usable web interface for image-based transliteration.

The website can:

- Accept uploaded images.
- Accept image URLs.
- Preview the image.
- Send the image to the backend.
- Display recognized text.
- Display transliteration output.
- Display raw backend response.

### We built a backend OCR/transliteration pipeline

The backend can:

- Read image input as data URL or file path.
- Run OCR through the configured backend.
- Transliterate recognized text using Sanscript.
- Return structured JSON to the frontend.

### We added multiple OCR backend paths

The project now supports:

```text
Mock OCR
Local Tesseract OCR
Self-hosted GOT-OCR backend
```

This is useful because we can separate:

```text
website bugs vs OCR model quality problems
```

### We created a repeatable evaluation script

The script:

```text
scripts/batch-eval.js
```

can test 20 sample images and produce:

```text
batch-eval-report.md
```

This gives measurable accuracy instead of manual guessing.

### We identified the true bottleneck

The biggest achievement was discovering the real blocker:

```text
The app is not failing mainly because of frontend/backend code.
The app is failing because the OCR models tested are not good enough for the Indic scripts in our sample set.
```

This is important because it prevents us from wasting time redesigning the website when the actual issue is OCR recognition quality.

## 5. Final Results

### Mock OCR result

```text
20/20 exact
Average score: 1.00
```

Meaning:

```text
Website + backend + transliteration + test flow are working.
```

### Tesseract OCR result

```text
1/20 exact
Average score: 0.08
```

Meaning:

```text
Tesseract is too weak for this Indic OCR use case.
```

### GOT-OCR result

```text
3/20 exact
Average score: 0.15
```

Meaning:

```text
GOT-OCR runs successfully, but still does not recognize these Indic samples reliably.
```

## 6. Final Diagnosis

The current system architecture is correct:

```text
Image input -> OCR backend -> script transliteration -> website output
```

The current implementation is also working technically.

The failure is mainly here:

```text
OCR backend accuracy for Indic scripts
```

Not mainly here:

```text
Website
API request flow
Transliteration logic
Cropping for current word-crop tests
Dataset labels
```

## 7. Best Next Direction

The next improvement should not be another frontend rebuild.

The best next direction is to use a better OCR model specifically trained for Indian scene text or Indic printed text.

Good next candidates:

```text
TrOCR-style Indic OCR models
Indian Scene Text Recognition models
AI4Bharat/Indic-focused OCR models if available
PaddleOCR with Indic recognition support
Fine-tuned OCR model on the Indian Scene Text Dataset
```

For full street-sign photos, the final production pipeline should be:

```text
Full image -> text detection/cropping -> Indic OCR recognition -> transliteration -> UI output
```

But for our current cropped test images, the priority is:

```text
better Indic OCR recognition model
```

## 8. Short Summary

We achieved a working website and backend pipeline.

We tested the full flow with mock OCR, Tesseract OCR, and GOT-OCR.

We proved the website is not the main problem.

We lost accuracy at the OCR recognition stage.

Cropping is useful for real street photos, but it is not the main reason for the low score in the current 20-image test set.

The next real breakthrough will come from replacing the OCR backend with a model trained specifically for Indic scene text.
