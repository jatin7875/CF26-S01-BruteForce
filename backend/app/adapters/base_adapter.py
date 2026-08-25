import abc
from typing import Any
from app.schemas.event import EventEnvelope

class BaseAdapter(abc.ABC):
    """Base class for normalizing external API data into CityPulse EventEnvelope."""
    
    @abc.abstractmethod
    def normalize(self, raw_data: Any) -> EventEnvelope | None:
        """
        Convert provider-specific raw data into a standard EventEnvelope.
        Return None if the raw data does not warrant an event (e.g., normal weather).
        """
        pass
