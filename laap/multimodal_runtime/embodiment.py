from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from typing import Any,Protocol

class DeviceKind(str,Enum):
    PHONE="phone"; PC="pc"; CAR="car"; ROBOT="robot"; ESP32="esp32"; RASPBERRY_PI="raspberry_pi"; XR="xr"

@dataclass(frozen=True)
class DeviceCommand:
    device_id:str
    kind:DeviceKind
    action:str
    parameters:dict[str,Any]
    requires_authorization:bool=True

class DeviceAdapter(Protocol):
    async def execute(self,command:DeviceCommand)->dict[str,Any]: ...

class EmbodiedDeviceGateway:
    def __init__(self): self.adapters:dict[str,DeviceAdapter]={}
    def register(self,device_id:str,adapter:DeviceAdapter): self.adapters[device_id]=adapter
    async def dispatch(self,command:DeviceCommand)->dict[str,Any]:
        if command.requires_authorization:
            return {"status":"authorization_required","device_id":command.device_id,"action":command.action}
        adapter=self.adapters.get(command.device_id)
        if not adapter: return {"status":"adapter_required","device_id":command.device_id}
        return await adapter.execute(command)
