"""Research-episode memory for reproducible mathematical discovery."""
from __future__ import annotations
from .models import ResearchEpisode

class ResearchMemory:
    def __init__(self) -> None:
        self.episodes: dict[str, ResearchEpisode] = {}

    def start(self, episode: ResearchEpisode) -> ResearchEpisode:
        if episode.id in self.episodes:
            raise ValueError(f"Research episode already exists: {episode.id}")
        self.episodes[episode.id]=episode
        return episode

    def get(self, episode_id: str) -> ResearchEpisode:
        return self.episodes[episode_id]

    def record_lesson(self, episode_id: str, lesson: str) -> None:
        self.episodes[episode_id].lessons.append(lesson)
