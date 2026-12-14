
import requests
from django.conf import settings


def upload_video_to_bunny(title, video_path):

    library_id = settings.BUNNY_LIBRARY_ID
    api_key = settings.BUNNY_API_KEY

    # Create video
    create_url = (
        f"https://video.bunnycdn.com/library/{library_id}/videos"
    )

    headers = {
        "AccessKey": api_key,
        "Content-Type": "application/json",
    }

    create_response = requests.post(
        create_url,
        json={"title": title},
        headers=headers,
        timeout=30,
    )

    create_response.raise_for_status()

    video_data = create_response.json()
    video_id = video_data["guid"]

    # Upload video file
    upload_url = (
        f"https://video.bunnycdn.com/library/"
        f"{library_id}/videos/{video_id}"
    )

    with open(video_path, "rb") as video_file:
        upload_response = requests.put(
            upload_url,
            data=video_file,
            headers={"AccessKey": api_key},
            timeout=600,
        )

    upload_response.raise_for_status()

    return {
        "video_id": video_id,
        "video_url": (
            f"https://{settings.BUNNY_CDN_HOSTNAME}/{video_id}/playlist.m3u8"
        ),
    }
