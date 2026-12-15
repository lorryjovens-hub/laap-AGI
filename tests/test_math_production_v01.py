import pytest
from laap_math.models_gateway.base import ModelRequest
from laap_math.models_gateway.mock import MockResearchModel
from laap_math.models_gateway.router import ModelRouter
from laap_math.api.schemas import SearchRequest

@pytest.mark.asyncio
async def test_model_router_uses_provider():
    result = await ModelRouter({"mock": MockResearchModel()}).generate(ModelRequest(task="research", prompt="test"))
    assert result.provider == "mock"
    assert "test" in result.text

def test_search_request_validation():
    with pytest.raises(ValueError): SearchRequest("")
    with pytest.raises(ValueError): SearchRequest("x", 101)
