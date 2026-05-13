from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider,
    QDoubleSpinBox, QSpinBox, QCheckBox, QPushButton,
    QScrollArea, QFrame, QMessageBox, QSizePolicy
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

from core.audio_export import export_audio
from core.silence_detect import detect_silence
from core.timeline_edit import apply_ripple_deletes, preview_regions


class AnalyzeWorker(QThread):
    finished = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, threshold_db, min_duration, padding_before, padding_after):
        super().__init__()
        self.threshold_db = threshold_db
        self.min_duration = min_duration
        self.padding_before = padding_before
        self.padding_after = padding_after

    def run(self):
        try:
            wav_path, frame_rate, _ = export_audio()
            raw_intervals = detect_silence(wav_path, self.threshold_db, self.min_duration)
            regions = preview_regions(
                raw_intervals, frame_rate,
                self.padding_before, self.padding_after
            )
            self.finished.emit(regions)
        except Exception as e:
            self.error.emit(str(e))


class SilenceCutPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NonVerbal")
        self.setMinimumWidth(380)
        self.setWindowFlags(Qt.Tool | Qt.WindowStaysOnTopHint)

        self._regions = []
        self._wav_path = None
        self._frame_rate = None
        self._worker = None

        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(12)
        root.setContentsMargins(16, 16, 16, 16)

        # ── Title ──────────────────────────────────────────────
        title = QLabel("NonVerbal")
        title.setFont(QFont("sans-serif", 14, QFont.Medium))
        root.addWidget(title)

        # ── Threshold ──────────────────────────────────────────
        root.addWidget(self._section_label("Silence threshold"))
        thresh_row = QHBoxLayout()
        self.threshold_slider = QSlider(Qt.Horizontal)
        self.threshold_slider.setRange(-60, -20)
        self.threshold_slider.setValue(-40)
        self.threshold_slider.setTickInterval(5)
        self.threshold_slider.valueChanged.connect(self._update_threshold_label)
        self.threshold_label = QLabel("-40 dB")
        self.threshold_label.setMinimumWidth(52)
        self.threshold_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        thresh_row.addWidget(self.threshold_slider)
        thresh_row.addWidget(self.threshold_label)
        root.addLayout(thresh_row)

        # ── Minimum duration ───────────────────────────────────
        root.addWidget(self._section_label("Minimum silence duration (seconds)"))
        self.min_duration_spin = QDoubleSpinBox()
        self.min_duration_spin.setRange(0.1, 10.0)
        self.min_duration_spin.setValue(0.5)
        self.min_duration_spin.setSingleStep(0.1)
        self.min_duration_spin.setDecimals(2)
        root.addWidget(self.min_duration_spin)

        # ── Padding ────────────────────────────────────────────
        root.addWidget(self._section_label("Padding (frames)"))
        pad_row = QHBoxLayout()

        pad_before_col = QVBoxLayout()
        pad_before_col.addWidget(QLabel("Before cut"))
        self.pad_before_spin = QSpinBox()
        self.pad_before_spin.setRange(0, 30)
        self.pad_before_spin.setValue(3)
        pad_before_col.addWidget(self.pad_before_spin)

        pad_after_col = QVBoxLayout()
        pad_after_col.addWidget(QLabel("After cut"))
        self.pad_after_spin = QSpinBox()
        self.pad_after_spin.setRange(0, 30)
        self.pad_after_spin.setValue(3)
        pad_after_col.addWidget(self.pad_after_spin)

        pad_row.addLayout(pad_before_col)
        pad_row.addSpacing(16)
        pad_row.addLayout(pad_after_col)
        pad_row.addStretch()
        root.addLayout(pad_row)

        # ── Preview toggle ─────────────────────────────────────
        self.preview_check = QCheckBox("Preview before applying")
        self.preview_check.setChecked(True)
        root.addWidget(self.preview_check)

        # ── Divider ────────────────────────────────────────────
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        root.addWidget(line)

        # ── Results area ───────────────────────────────────────
        self.status_label = QLabel("No analysis run yet.")
        self.status_label.setWordWrap(True)
        root.addWidget(self.status_label)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setMinimumHeight(120)
        self.scroll.setMaximumHeight(200)
        self.scroll.setVisible(False)

        self.result_container = QWidget()
        self.result_layout = QVBoxLayout(self.result_container)
        self.result_layout.setSpacing(4)
        self.result_layout.setContentsMargins(4, 4, 4, 4)
        self.scroll.setWidget(self.result_container)
        root.addWidget(self.scroll)

        # ── Action buttons ─────────────────────────────────────
        btn_row = QHBoxLayout()
        self.analyze_btn = QPushButton("Analyze")
        self.analyze_btn.clicked.connect(self._on_analyze)
        self.apply_btn = QPushButton("Apply")
        self.apply_btn.setEnabled(False)
        self.apply_btn.clicked.connect(self._on_apply)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self._on_cancel)
        btn_row.addWidget(self.analyze_btn)
        btn_row.addWidget(self.apply_btn)
        btn_row.addWidget(self.cancel_btn)
        root.addLayout(btn_row)

        self.adjustSize()

    # ── Helpers ────────────────────────────────────────────────

    def _section_label(self, text):
        lbl = QLabel(text)
        font = lbl.font()
        font.setWeight(QFont.Medium)
        lbl.setFont(font)
        return lbl

    def _update_threshold_label(self, value):
        self.threshold_label.setText(f"{value} dB")

    def _clear_results(self):
        while self.result_layout.count():
            item = self.result_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    # ── Slots ──────────────────────────────────────────────────

    def _on_analyze(self):
        self._clear_results()
        self._regions = []
        self.apply_btn.setEnabled(False)
        self.scroll.setVisible(False)
        self.status_label.setText("Analyzing…")
        self.analyze_btn.setEnabled(False)

        self._worker = AnalyzeWorker(
            threshold_db=self.threshold_slider.value(),
            min_duration=self.min_duration_spin.value(),
            padding_before=self.pad_before_spin.value(),
            padding_after=self.pad_after_spin.value(),
        )
        self._worker.finished.connect(self._on_analysis_done)
        self._worker.error.connect(self._on_analysis_error)
        self._worker.start()

    def _on_analysis_done(self, regions):
        self.analyze_btn.setEnabled(True)
        self._regions = regions

        if not regions:
            self.status_label.setText("No silence regions found with current settings.")
            return

        total_frames = sum(r["duration_frames"] for r in regions)
        self.status_label.setText(
            f"Found {len(regions)} silence region(s) · "
            f"{total_frames} frames ({total_frames / 24:.1f}s) will be removed."
        )

        if self.preview_check.isChecked():
            for r in regions:
                row = QLabel(
                    f"  {r['start_tc']} → {r['end_tc']}  ({r['duration_frames']} frames)"
                )
                row.setFont(QFont("monospace", 10))
                self.result_layout.addWidget(row)
            self.scroll.setVisible(True)

        self.apply_btn.setEnabled(True)

    def _on_analysis_error(self, message):
        self.analyze_btn.setEnabled(True)
        self.status_label.setText(f"Error: {message}")
        QMessageBox.critical(self, "NonVerbal Error", message)

    def _on_apply(self):
        if not self._regions:
            return
        confirm = QMessageBox.question(
            self, "Apply edits",
            f"Ripple delete {len(self._regions)} silence region(s)? This cannot be undone.",
            QMessageBox.Yes | QMessageBox.Cancel
        )
        if confirm != QMessageBox.Yes:
            return

        try:
            apply_ripple_deletes(self._regions)
            self.status_label.setText(f"Done. {len(self._regions)} region(s) removed.")
        except Exception as e:
            QMessageBox.critical(self, "NonVerbal Error", str(e))
        finally:
            self._on_cancel()

    def _on_cancel(self):
        self._clear_results()
        self._regions = []
        self.apply_btn.setEnabled(False)
        self.scroll.setVisible(False)
        self.status_label.setText("No analysis run yet.")
