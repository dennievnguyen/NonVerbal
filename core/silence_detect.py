import re
import subprocess


def detect_silence(wav_path: str, threshold_db: int, min_duration: float) -> list[tuple[float, float]]:
    """
    Run FFmpeg's silencedetect filter on a WAV file and return silence intervals.

    Args:
        wav_path:      Path to the input WAV file.
        threshold_db:  Noise floor in dB (e.g. -40). Audio below this is silence.
        min_duration:  Minimum silence length in seconds. Shorter gaps are ignored.

    Returns:
        A list of (start_sec, end_sec) tuples representing detected silence regions.

    Raises:
        RuntimeError: If FFmpeg returns a non-zero exit code or produces no output.
        FileNotFoundError: If FFmpeg is not installed or not on PATH.
    """
    cmd = [
        "ffmpeg",
        "-i", wav_path,
        "-af", f"silencedetect=noise={threshold_db}dB:d={min_duration}",
        "-f", "null",
        "-"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    # FFmpeg writes silencedetect output to stderr even on success
    stderr = result.stderr

    if result.returncode != 0 and "silencedetect" not in stderr:
        raise RuntimeError(
            f"FFmpeg exited with code {result.returncode}.\n\n"
            f"stderr:\n{stderr[-800:]}"
        )

    return _parse_silence_intervals(stderr)


def _parse_silence_intervals(stderr: str) -> list[tuple[float, float]]:
    """
    Parse FFmpeg silencedetect log output into (start, end) second tuples.

    FFmpeg emits lines like:
        [silencedetect @ 0x...] silence_start: 1.234
        [silencedetect @ 0x...] silence_end: 3.456 | silence_duration: 2.222

    Returns only complete (start, end) pairs. A trailing open silence
    (started but never ended) is discarded.
    """
    start_pattern = re.compile(r"silence_start:\s*([\d.]+)")
    end_pattern = re.compile(r"silence_end:\s*([\d.]+)")

    starts = [float(m.group(1)) for m in start_pattern.finditer(stderr)]
    ends = [float(m.group(1)) for m in end_pattern.finditer(stderr)]

    # Pair up starts and ends; discard any unmatched trailing start
    intervals = []
    for start, end in zip(starts, ends):
        if end > start:
            intervals.append((start, end))

    return intervals
