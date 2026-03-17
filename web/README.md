# Word Forge (Flask)

A small Flask web app with:
- A right-side word bank
- A main canvas where words can be dropped
- Drag-overlap combination between two word tokens

## Run locally

1. Create and activate your virtual environment (if not already active).
2. Install dependencies:

   pip install -r requirements.txt

3. Start the app:

   flask --app app run --debug

4. Open the printed local URL in your browser.

## How to use

- Drag a word chip from the right panel into the canvas.
- Drag one canvas token onto another.
- If they overlap enough, they are combined into a new token using the Flask `/api/combine` endpoint.
