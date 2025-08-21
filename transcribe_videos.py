#!/usr/bin/env python3
import os
import subprocess
import re
import argparse
from pathlib import Path
import whisper

def transcribe_video(video_path: Path, transcriptions_dir: Path, model_name: str, language: str):
    """
    Transcribes a single video file using whisper.
    """
    print(f"Transcribing {video_path.name}...")
    try:
        model = whisper.load_model(model_name)
        result = model.transcribe(str(video_path), language=language)
        
        transcription_file = transcriptions_dir / f"{video_path.stem}.txt"
        with open(transcription_file, "w", encoding="utf-8") as f:
            f.write(result["text"])
            
        print(f"Finished transcription for {video_path.name}. Saved to {transcription_file.name}")

    except Exception as e:
        print(f"Error transcribing {video_path.name}: {e}")

def main():
    """
    Main function to handle argument parsing and video transcription.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("videos_dir", type=Path, help="Directory containing video files.")
    ap.add_argument("transcriptions_dir", type=Path, help="Directory to save transcription files.")
    ap.add_argument("--model", default="tiny", help="Whisper model to use (e.g., tiny, base, small, medium, large).")
    ap.add_argument("--language", default="pt", help="Language of the videos.")
    args = ap.parse_args()

    videos_dir = args.videos_dir
    transcriptions_dir = args.transcriptions_dir
    model_name = args.model
    language = args.language

    transcriptions_dir.mkdir(parents=True, exist_ok=True)

    for video_file in videos_dir.glob("*.mp4"):
        transcribe_video(video_file, transcriptions_dir, model_name, language)
    
    print(f"\nTranscription process completed. Check the '{transcriptions_dir}' directory for results.")

if __name__ == "__main__":
    main()
