"""Pydantic models for the NetPulse application."""

import ipaddress
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator


def _validate_ipv4(value: str) -> str:
	try:
		address = ipaddress.ip_address(value)
	except ValueError as exc:
		raise ValueError("ip_address must be a valid IPv4 address") from exc

	if not isinstance(address, ipaddress.IPv4Address):
		raise ValueError("ip_address must be an IPv4 address")

	return str(address)


IPv4AddressString = Annotated[str, AfterValidator(_validate_ipv4)]
DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
	model_config = ConfigDict(
		json_schema_extra={
			"examples": [
				{
					"device_id": "RTR-101",
					"name": "Branch Router",
					"device_type": "router",
					"ip_address": "192.168.10.1",
					"status": "online",
				}
			]
		}
	)

	device_id: str = Field(max_length=64)
	name: str = Field(max_length=120)
	device_type: DeviceType
	ip_address: IPv4AddressString
	status: DeviceStatus = "online"

	@field_validator("device_id", "name")
	@classmethod
	def reject_blank_text(cls, value: str) -> str:
		if not value.strip():
			raise ValueError("Must not be blank")
		return value


class DeviceResponse(BaseModel):
	device_id: str
	name: str
	device_type: DeviceType
	ip_address: IPv4AddressString
	status: DeviceStatus


class DeviceListQuery(BaseModel):
	status: DeviceStatus | None = None
	device_type: DeviceType | None = None
	search: str | None = Field(default=None, max_length=120, description="Case-insensitive device name search")
	limit: int | None = Field(default=None, ge=1, le=100)
	offset: int | None = Field(default=None, ge=0)


class StatusUpdate(BaseModel):
	model_config = ConfigDict(json_schema_extra={"examples": [{"status": "offline"}]})

	status: DeviceStatus


class DeviceSummary(BaseModel):
	total_devices: int
	online_count: int
	offline_count: int
	device_types: list[DeviceType]


class DeviceProbeResponse(BaseModel):
	device_id: str
	reachable: bool
	simulated: bool


class AlertResponse(BaseModel):
	device_id: str
	message: str
	timestamp: datetime
