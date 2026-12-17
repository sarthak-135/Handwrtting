# Handwriting Studio

A desktop editor that assembles scanned words and individual letters into a handwritten page. Preview a short passage, adjust the text and save the rendered image.

## Run locally

Use Python 3 with Tkinter. Run these commands from the repository root in an activated virtual environment.

```sh
cd App/app
python -m pip install -r requirements.txt
python -m tkinter
python app.py
```

Close the Tkinter test window before launching the editor. If the test window fails to open, check that Python has Tk support and a graphical display.

## Make a page

1. Load the sample text or type a few sentences.
2. Click **Generate Handwriting** and inspect the preview.
3. Click **Save High-Res Image** and open the saved file to check the final line.

The renderer produces one page at a time. Split longer passages into separate pages if the ending is missing. Spacing and letter choices can vary between renders.

## Project files

| File | Purpose |
| --- | --- |
| [app.py](App/app/app.py) | Tkinter editor, preview and save dialog |
| [handwriting.py](App/app/handwriting.py) | Word assembly, placement, page dimensions and ink colour |
| [selection.py](App/app/selection.py) | Allowed sample indices for each letter |
| [lib](App/app/lib) | Image samples and matching JSON indexes |

Keep the image folders and JSON indexes together. When adding samples, use handwriting you have permission to share.
