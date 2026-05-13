import os
import tempfile


def get_resolve():
    """
    Import and return the Resolve scripting module.
    Raises RuntimeError if Resolve is not running or the API is unavailable.
    """
    try:
        import DaVinciResolveScript as dvr
        resolve = dvr.scriptapp("Resolve")
        if resolve is None:
            raise RuntimeError("Could not connect to DaVinci Resolve. Is it running?")
        return resolve
    except ImportError:
        raise RuntimeError(
            "DaVinciResolveScript module not found. "
            "Ensure the plugin is launched from within DaVinci Resolve's Scripts menu."
        )


def get_active_timeline():
    """
    Return (timeline, frame_rate, duration_frames) for the currently active timeline.
    """
    resolve = get_resolve()
    project_manager = resolve.GetProjectManager()
    project = project_manager.GetCurrentProject()
    if project is None:
        raise RuntimeError("No project is currently open in DaVinci Resolve.")

    timeline = project.GetCurrentTimeline()
    if timeline is None:
        raise RuntimeError("No timeline is currently active.")

    frame_rate = float(timeline.GetSetting("timelineFrameRate"))
    duration_frames = timeline.GetEndFrame() - timeline.GetStartFrame()

    return timeline, frame_rate, duration_frames


def export_audio():
    """
    Export the active timeline's audio as a mixed-down WAV to the system temp directory.

    Returns:
        tuple: (wav_path: str, frame_rate: float, duration_frames: int)
    """
    timeline, frame_rate, duration_frames = get_active_timeline()
    resolve = get_resolve()
    project = resolve.GetProjectManager().GetCurrentProject()

    tmp_dir = tempfile.gettempdir()
    wav_filename = "nonverbal_temp_audio.wav"
    wav_path = os.path.join(tmp_dir, wav_filename)

    # Remove any leftover temp file from a previous run
    if os.path.exists(wav_path):
        os.remove(wav_path)

    # Configure render settings for audio-only WAV export
    project.SetRenderSettings({
        "SelectAllFrames": True,
        "ExportVideo": False,
        "ExportAudio": True,
        "AudioCodec": "LinearPCM",
        "AudioBitDepth": 24,
        "AudioSampleRate": 48000,
        "TargetDir": tmp_dir,
        "CustomName": os.path.splitext(wav_filename)[0],
        "UniqueFilenameStyle": 0,
    })

    project.AddRenderJob()
    project.StartRendering()

    # Poll until render finishes (blocking)
    import time
    while project.IsRenderingInProgress():
        time.sleep(0.5)

    project.DeleteAllRenderJobs()

    # Resolve may append format extension — locate the exported file
    for fname in os.listdir(tmp_dir):
        if fname.startswith("nonverbal_temp_audio") and fname.endswith(".wav"):
            wav_path = os.path.join(tmp_dir, fname)
            break

    if not os.path.exists(wav_path):
        raise RuntimeError(
            "Audio export failed. The WAV file was not created. "
            "Check Resolve's render settings and try again."
        )

    return wav_path, frame_rate, duration_frames


def cleanup_audio(wav_path: str):
    """
    Delete the temporary WAV file if it exists.
    Safe to call even if the file has already been removed.
    """
    try:
        if wav_path and os.path.exists(wav_path):
            os.remove(wav_path)
    except OSError:
        pass
