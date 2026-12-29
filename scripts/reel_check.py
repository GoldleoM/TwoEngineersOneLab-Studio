"""Local checks for common Instagram Reel issues. No login or media transfer."""
import json
from pathlib import Path
import struct
import subprocess

import av
import imageio_ffmpeg


def boxes(stream, start, end, parents=()):
    """Read MP4 headers, skipping the payload of mdat and other leaf boxes."""
    while start < end:
        stream.seek(start)
        header = stream.read(8)
        if len(header) != 8:
            raise ValueError('Incomplete MP4 box header.')
        size, kind = struct.unpack('>I4s', header)
        if size == 1:
            size = int.from_bytes(stream.read(8), 'big')
        elif size == 0:
            size = end - start
        stop = start + size
        if not stream.tell() <= stop <= end:
            raise ValueError('Invalid MP4 box length.')
        path = parents + (kind,)
        yield path
        if path in ((b'moov',), (b'moov', b'trak'), (b'moov', b'trak', b'edts')):
            yield from boxes(stream, stream.tell(), stop, path)
        start = stop


def report(path):
    size = path.stat().st_size
    with path.open('rb') as stream:
        atoms = list(boxes(stream, 0, size))
    if (b'moov',) not in atoms or (b'mdat',) not in atoms:
        raise ValueError('Expected a complete MP4 or MOV with moov and mdat.')
    fast = atoms.index((b'moov',)) < atoms.index((b'mdat',))
    edits = (b'moov', b'trak', b'edts', b'elst') in atoms
    with av.open(str(path), format='mov') as movie:
        if not movie.streams.video or not movie.streams.audio:
            raise ValueError('Expected both video and audio for this channel.')
        video = movie.streams.video[0]
        v = video.codec_context
        a = movie.streams.audio[0].codec_context
        fps = float(video.average_rate or 0)
        seconds = (movie.duration or 0) / av.time_base
        checks = [
            (fast, 'moov must precede mdat'),
            (not edits, 'edit list present'),
            (size <= 300_000_000, 'over 300 MB'),
            (3 <= seconds <= 900, 'duration outside 3-900 seconds or unknown'),
            (v.width <= 1920, 'width over 1920'),
            (23 <= fps <= 60, 'check frame rate'),
            (v.name in ('h264', 'hevc') and v.pix_fmt == 'yuv420p', 'check codec or pixel format'),
            ((v.bit_rate or 0) <= 25_000_000, 'average video bitrate over 25 Mbps'),
            (a.name == 'aac' and 0 < a.sample_rate <= 48000 and a.channels in (1, 2),
             'check audio codec, sample rate or channels'),
            (abs((a.bit_rate or 0) - 128000) <= 12800, 'check 128 kbps audio target'),
        ]
        return dict(bytes=size, seconds=round(seconds, 3), width=v.width, height=v.height,
                    fps=round(fps, 3), video=v.name, pixel_format=v.pix_fmt, audio=a.name,
                    audio_hz=a.sample_rate, channels=a.channels, audio_bps=a.bit_rate,
                    moov_first=fast, edit_list=edits, warnings=[msg for ok, msg in checks if not ok])


def inspect(source, output=None):
    source = Path(source).resolve()
    if not source.is_file():
        raise ValueError('Provide the path to an existing local MP4 or MOV.')
    print(json.dumps(report(source), indent=2))
    if output is None:
        return
    dest = Path(output).resolve()
    if dest.exists() or dest.suffix.lower() != '.mp4' or not dest.parent.is_dir():
        raise ValueError('Choose a new .mp4 path in an existing directory.')
    filters = ('scale=1080:1920:force_original_aspect_ratio=decrease:force_divisible_by=2,'
               'pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30')
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-n', '-v', 'error', '-xerror',
        '-protocol_whitelist', 'file', '-f', 'mov', '-i', str(source),
        '-map', '0:v:0', '-map', '0:a:0', '-map_metadata', '-1', '-map_chapters', '-1',
        '-vf', filters, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
        '-maxrate', '8M', '-bufsize', '12M', '-pix_fmt', 'yuv420p', '-bf', '0',
        '-g', '60', '-x264-params', 'open-gop=0', '-c:a', 'aac', '-ar', '48000',
        '-ac', '2', '-b:a', '128k', '-use_editlist', '0', '-movflags', '+faststart',
        str(dest)], check=True)
    print('Separate local copy for review. Verify framing, sync and duration before approval.')
    print(json.dumps(report(dest), indent=2))
