from core.audio_export import get_resolve


def _seconds_to_frames(seconds: float, frame_rate: float) -> int:
    return round(seconds * frame_rate)


def _frames_to_timecode(frames: int, frame_rate: float) -> str:
    """Convert a frame count to a HH:MM:SS:FF timecode string."""
    fps = int(frame_rate)
    ff = frames % fps
    total_seconds = frames // fps
    ss = total_seconds % 60
    mm = (total_seconds // 60) % 60
    hh = total_seconds // 3600
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def preview_regions(
    raw_intervals: list[tuple[float, float]],
    frame_rate: float,
    padding_before: int,
    padding_after: int,
) -> list[dict]:
    """
    Convert raw (start_sec, end_sec) intervals into annotated region dicts,
    applying padding and discarding any interval that collapses to zero frames.

    Args:
        raw_intervals:  Output of silence_detect.detect_silence().
        frame_rate:     Timeline frame rate (e.g. 24.0, 29.97, 30.0).
        padding_before: Frames to leave intact before the cut start.
        padding_after:  Frames to leave intact after the cut end.

    Returns:
        List of region dicts with keys:
            start_frame, end_frame, duration_frames, start_tc, end_tc
    """
    regions = []

    for start_sec, end_sec in raw_intervals:
        start_frame = _seconds_to_frames(start_sec, frame_rate) + padding_before
        end_frame = _seconds_to_frames(end_sec, frame_rate) - padding_after

        if end_frame <= start_frame:
            # Padding consumed the entire silence region — skip it
            continue

        regions.append({
            "start_frame": start_frame,
            "end_frame": end_frame,
            "duration_frames": end_frame - start_frame,
            "start_tc": _frames_to_timecode(start_frame, frame_rate),
            "end_tc": _frames_to_timecode(end_frame, frame_rate),
        })

    return regions


def apply_ripple_deletes(regions: list[dict]):
    """
    Perform ripple deletes on the active timeline for each region in the list.

    Regions are processed in REVERSE order (end of timeline first) so that
    earlier timecodes are not shifted before they are processed.

    Args:
        regions: List of region dicts as returned by preview_regions().

    Raises:
        RuntimeError: If Resolve API calls fail or no timeline is active.
    """
    resolve = get_resolve()
    project = resolve.GetProjectManager().GetCurrentProject()
    timeline = project.GetCurrentTimeline()

    if timeline is None:
        raise RuntimeError("No active timeline found when attempting to apply edits.")

    # Sort descending by start_frame so we work from the end backwards
    sorted_regions = sorted(regions, key=lambda r: r["start_frame"], reverse=True)

    for region in sorted_regions:
        start_tc = region["start_tc"]
        end_tc = region["end_tc"]

        # Move playhead to the start of the silence region
        timeline.SetCurrentTimecode(start_tc)

        # Select the range and ripple delete
        # Resolve API: SetInPoint / SetOutPoint mark the range on the timeline ruler
        timeline.SetInPoint(start_tc)
        timeline.SetOutPoint(end_tc)

        # DeleteClips with ripple=True closes the gap
        timeline.DeleteClips(True)

    # Clear in/out points after all edits
    timeline.ClearInPoint()
    timeline.ClearOutPoint()
