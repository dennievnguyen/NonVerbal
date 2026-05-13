import sys
import subprocess

def check_ffmpeg():
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        return True
    except FileNotFoundError:
        return False

def main():
    if not check_ffmpeg():
        try:
            from PyQt5.QtWidgets import QApplication, QMessageBox
            app = QApplication(sys.argv)
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Critical)
            msg.setWindowTitle("SilenceCut — Missing Dependency")
            msg.setText("FFmpeg was not found on your system PATH.")
            msg.setInformativeText(
                "SilenceCut requires FFmpeg to analyze audio.\n\n"
                "Install it from https://ffmpeg.org and ensure it is accessible via PATH, then relaunch the plugin."
            )
            msg.exec_()
        except Exception:
            print("[SilenceCut] ERROR: FFmpeg not found. Install it and ensure it is on PATH.")
        return

    try:
        from PyQt5.QtWidgets import QApplication
        from ui.panel import SilenceCutPanel

        app = QApplication.instance() or QApplication(sys.argv)
        panel = SilenceCutPanel()
        panel.show()
        app.exec_()

    except ImportError as e:
        print(f"[SilenceCut] ERROR: Failed to import module — {e}")
    except Exception as e:
        print(f"[SilenceCut] ERROR: Unexpected error — {e}")

if __name__ == "__main__":
    main()
