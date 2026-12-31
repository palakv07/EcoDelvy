"""Validation for problem files. Unknown fields are ignored."""

from typing import Annotated, Dict, List, Optional, Tuple, Union

from pydantic import BaseModel, Field, model_validator

Latitude = Annotated[float, Field(ge=-90, le=90)]
Longitude = Annotated[float, Field(ge=-180, le=180)]
LatLon = Tuple[Latitude, Longitude]


class TimeWindow(BaseModel):
    start_min: int = Field(ge=0, le=2880)
    end_min: int = Field(ge=0, le=2880)

    @model_validator(mode="after")
    def ordered(self):
        if self.end_min < self.start_min:
            raise ValueError("end_min must not be before start_min")
        return self


class Depot(BaseModel):
    location: LatLon
    time_window: Optional[TimeWindow] = None


class Vehicle(BaseModel):
    id: Union[str, int]
    type: Optional[str] = None
    capacity_units: int = Field(ge=0)
    time_window: Optional[TimeWindow] = None


class Customer(BaseModel):
    id: Union[str, int]
    name: Optional[str] = None
    location: LatLon
    demand_units: Optional[int] = Field(None, ge=0)
    demands_units: Optional[Dict[str, int]] = None
    time_window: Optional[TimeWindow] = None
    time_windows: Optional[Dict[str, TimeWindow]] = None


class Metadata(BaseModel):
    date: Optional[str] = None
    date_range: Optional[List[str]] = None
    depot_time_window: Optional[TimeWindow] = None


class ProblemPayload(BaseModel):
    date: Optional[str] = None
    depot: Depot
    vehicles: List[Vehicle] = Field(min_length=1, max_length=500)
    customers: List[Customer] = Field(max_length=500)
    metadata: Optional[Metadata] = None

    def solve_date(self) -> str:
        if self.date:
            return self.date
        meta = self.metadata or Metadata()
        return meta.date or (meta.date_range or ["unknown"])[0]
