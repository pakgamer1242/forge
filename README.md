# Forge Console

A holographic 3D builder you control with **hand gestures** and **your voice**. Pull shapes out of a dock with a pinch, move and resize them in 3D, and talk to a built-in assistant that can build scenes for you. It is a single static page, so there is nothing to build or install.

The AI assistant runs on your own computer through [Ollama](https://ollama.com), so it is free and needs no account or API key.

## Features

- **Hand tracking** with MediaPipe Hands: smoothed cursor, pinch to grab, second-hand pinch to resize and twist, pinch empty space to orbit.
- **Voice commands**: say "Forge, add a red cube". Simple commands run instantly with no AI.
- **Local AI assistant** (Ollama, `qwen2.5:3b`) that answers questions and edits the scene with tools.
- Mouse and touch work too. Your last build is saved in the browser.

## Quick start

Camera and microphone permissions are remembered when the page is served from `localhost`, so use a tiny local server instead of double-clicking the file:

```bash
git clone https://github.com/<your-username>/forge-console.git
cd forge-console
python -m http.server 8000
```

Then open <http://localhost:8000> in **Chrome** or **Edge**.

## Free local AI (Ollama)

1. Install Ollama from <https://ollama.com>.
2. Download the model: `ollama pull qwen2.5:3b`
3. Keep Ollama running, then reload Forge. The panel should say a local model is online.

If the AI line says Ollama is blocking the page, allow the page's origin and restart Ollama.

Windows (Command Prompt):

```bat
setx OLLAMA_ORIGINS "http://localhost:8000"
```

macOS / Linux:

```bash
OLLAMA_ORIGINS="http://localhost:8000" ollama serve
```

Use `*` instead of the address only for quick testing, since it lets any website call your local Ollama.

## Voice commands

Say "Forge" first (you can turn that requirement off in the panel). Examples: `add a red cube`, `make it blue`, `bigger`, `delete`, `undo`, `snap on`, `clear`. Anything else goes to the AI assistant.

## Browser support and privacy

- Chrome or Edge on desktop works best. Hand tracking needs a webcam.
- Video from the camera is processed in your browser and is not uploaded.
- Chrome's speech recognition sends microphone audio to Google's servers. This is the browser's feature, not Forge's.
- AI requests go only to your local Ollama at `http://localhost:11434`.
- The page loads three.js, MediaPipe Hands and fonts from public CDNs, so it needs an internet connection.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Mic keeps asking for permission | Serve from `localhost` as above, then choose Allow. |
| "Listening keeps stopping" | Check your internet connection and mic. Chrome speech recognition is online only. |
| Camera does not start | Use Chrome on `localhost` or HTTPS and allow camera access. |
| AI says Ollama is blocking the page | Set `OLLAMA_ORIGINS` (see above) and fully restart Ollama. |
| AI cannot edit the scene | Use a tool-capable model such as `qwen2.5:3b` or `qwen2.5:7b`. |

## Deploy to GitHub Pages

Push the repository, then in **Settings > Pages** choose the `main` branch and the root folder. The camera and microphone work over HTTPS. The local AI needs your Ollama configured to allow the Pages address in `OLLAMA_ORIGINS`.

## License

[MIT](LICENSE)
