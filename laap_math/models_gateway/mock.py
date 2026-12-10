from .base import ModelRequest, ModelResponse
class MockResearchModel:
    provider = "mock"
    async def generate(self, request: ModelRequest) -> ModelResponse:
        return ModelResponse(text=f"[mock research response] {request.prompt}", model=request.model or "mock", provider=self.provider)
