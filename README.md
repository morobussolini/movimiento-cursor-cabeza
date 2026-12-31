# HeadCursor

**Low-cost hands-free cursor control using a standard webcam.**
Built solo for **HackTheCure** (Track C: *Healthcare Access & Equity*).

## The Problem
People with limited hand mobility often struggle to use standard computers or complete basic digital tasks such as booking medical appointments. Specialized assistive hardware (like eye-trackers) is usually expensive and hard to access.

## Solution
**HeadCursor** tracks the user's nose position in real time using MediaPipe and OpenCV, converting subtle head movements into smooth mouse control—no extra hardware required.

### Key Features
- **Head-tracking cursor movement:** Maps a calibrated active zone (`X: 0.430–0.570`, `Y: 0.580–0.720`) to the full screen, reducing neck strain.
- **Adaptive smoothing & deadzone:** Filters micro-tremors (`ZONA_MUERTA_PX = 8`) and dynamically lowers smoothing (`0.12` vs `0.35`) near small targets for finer precision.
- **Dwell click with floating overlay:** Triggers a left click after holding steady (`1.4 s` within `35 px`, `1.8 s` cooldown) with a transparent `tkinter` progress ring drawn around the actual cursor.
- **Vertical edge scrolling:** Moves pages up or down when holding the cursor near the top or bottom margins.
- **Global pause hotkey:** Toggle active/paused state from any window using **Right Ctrl** (plus `P` inside the OpenCV window).
- **Compact preview window:** Stays always-on-top so it doesn't obstruct web portals.

## Included Demo
This repository includes `demo.html`, a self-contained English medical appointment form (*"Medical Appointment Request"*) featuring large accessible inputs, radio cards, appointment slot buttons, a confirmation checkbox, and an **integrated on-screen virtual keyboard** to showcase text, numeric, selection, and scrolling workflows without relying on Windows' elevated OSK.

## Controls
| Key | Action |
| :--- | :--- |
| **Right Ctrl** | Global toggle: Active / Paused (works from any window) |
| **P** | Toggle Active / Paused (when OpenCV window is focused) |
| **ESC** | Close the application |
| **Mouse to corner** | PyAutoGUI failsafe (pauses control) |

## Installation & Usage
1. Clone this repository and enter the folder:
   ```bash
   git clone [https://github.com/morobussolini/movimiento-cursor-cabeza.git](https://github.com/morobussolini/movimiento-cursor-cabeza.git)
   cd movimiento-cursor-cabeza
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the tracker:
   ```bash
   python main.py
   ```
4. Open `demo.html` in Chrome, press **Right Ctrl** to activate, and interact with the form hands-free.

## Design Decisions & Known Limitations
- **Why dwell click instead of winks or lip gestures?** Facial gestures exclude users with facial asymmetry and slightly shift the nose landmark right before clicking. Dwell click is more universal, and the global pause hotkey helps mitigate the *Midas Touch* problem (accidental clicks while reading).
- **Lighting sensitivity:** Low-light environments reduce MediaPipe tracking stability.
- **Windows UIPI restriction:** Windows blocks normal scripts from clicking or drawing overlays over elevated system windows like `osk.exe`. For the web demo, an in-page virtual keyboard is used instead.