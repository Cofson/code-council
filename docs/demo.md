# Offline UI demo

Record a short animated GIF of the actual Web UI with the mock provider:

```bash
python -m pip install . playwright pillow
python -m playwright install chromium
python scripts/record_demo.py
```

The output is docs/demo.gif. The Record demo GitHub Actions workflow also produces it as a downloadable artifact. The mock output is explicitly labeled and is not a real AI review.

After inspecting the generated GIF, commit it to docs/demo.gif and embed it near the top of README.md:

```markdown
![Offline Code Council UI demo (mock findings)](docs/demo.gif)
```

Keep the existing real Ollama reports as evidence of actual AI analysis.
