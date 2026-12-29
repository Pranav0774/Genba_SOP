import sys


def video_and_language(default_video):
    video = sys.argv[1] if len(sys.argv) > 1 else default_video
    if video is None:
        return None, None
    language = "Japanese" if video.startswith("jap_") else "English"
    return video, language
