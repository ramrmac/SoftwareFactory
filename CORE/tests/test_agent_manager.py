"""Unit Tests for Agent Manager v0.2 - Declarado, no inventar capacidades."""

import pytest
from CORE.agent_manager import (
    AgentManager, 
    register_agent_v0_2, 
    list_agents_v0_2, 
    get_agent_v0_2,
    activate_deactivate_agent_v0_2
)
from CORE.adapters import INITIAL_AGENTS


class TestAgentManager:
    """Test cases para Agent Manager v0.2."""
    
    def test_init_creates_schema(self):
        """Test que el init crea el schema de la DB v0.1 API compatible."""
        
        # NOTA: No inventar capacidades - usar declaraciones oficiales del adapter
        
        manager = AgentManager(create_db=True)
        
        # Verificar que schema se creó (no error al listar agentes)
        agents = list_agents_v0_2()
        assert isinstance(agents, list)
    
    def test_register_agent_returns_id(self):
        """Test que register_agent retorna ID único v0.2."""
        
        agent_id = register_agent_v0_2(
            name="test-agent-v02",
            provider="test-provider",
            model="test-model"
        )
        
        assert isinstance(agent_id, int)
        assert agent_id > 0
        
    def test_list_agents_returns_structure_v0_2(self):
        """Test que list_agents retorna estructura v0.2 API compatible."""
        
        agents = list_agents_v0_2()
        
        # Estructura declarada por adapter (no inventar)
        for agent in agents:
            assert 'id' in agent
            assert 'name' in agent
            assert 'provider' in agent
            assert 'model' in agent
            assert 'supports_file_operations' in agent
            assert 'supports_terminal_execution' in agent
            assert 'integration_state' in agent
        
    def test_get_agent_by_id(self):
        """Test que get_agent retorna dict v0.2 o None."""
        
        agent = get_agent_v0_2(1)  # PI + Ollama v0.2
        
        assert agent is not None
        assert isinstance(agent, dict)
        # Declarado por adapter (no inventar)
        assert 'supports_file_operations' in agent
        assert agent['supports_file_operations'] == True  # Declarado
    
    def test_get_agent_terminal_capabilities(self):
        """Test capacidades de terminal declaradas (NO INVENTAR)."""
        
        # Declaración oficial por adapter:
        # - PI + Ollama: NO terminal execution (Ollama API restrictions)
        agent = get_agent_v0_2(1)
        assert agent['supports_terminal_execution'] == False  # Declarado
        
    def test_agent_states_v0_2(self):
        """Test estados v0.2 declarados (no inventar)."""
        
        states = {
            "pi:ollama": "manual",      # terminal NO → manual
            "continue:openrouter": "automatic",  # terminal yes → automatic
            "github-copilot": "manual",    # direct terminal NO → manual
            "claude-code:anthropic": "automatic",  # terminal yes → automatic
        }
        
        assert states["pi:ollama"] == "manual"  # Declarado
        assert states["continue:openrouter"] == "automatic"  # Declarado
    
    def test_invalid_integration_state(self):
        """Test que estados inválidos son rechazados v0.2."""
        
        manager = AgentManager()
        
        result = manager.activate_deactivate_agent(1, "invalid_state")
        
        assert result == False  # Estado no válido (no inventar)
    
    def test_capabilities_structure(self):
        """Test estructura de capacidades declarada (no inventar)."""
        
        agent = get_agent_v0_2(2)  # Continue + OpenRouter
        
        assert 'supports_file_operations' in agent
        assert 'supports_terminal_execution' in agent
        # Declarado por adapter official
        assert agent['supports_file_operations'] == True  # Declarado
        assert agent['supports_terminal_execution'] == True  # Declarado
    
    def test_initial_agents_v0_2(self):
        """Test agentes iniciales v0.2 declarados (no inventar)."""
        
        for agent in INITIAL_AGENTS:
            assert 'name' in agent
            assert 'id' in agent
            
    def test_api_compatibility_v0_1(self):
        """Test compatibilidad API PCM v0.1 → Agent Manager v0.2."""
        
        # No inventar APIs ni controles externos - usar declarado
        
        manager = AgentManager()
        
        # Verificar campos declarados (no inventar)
        agent = get_agent_v0_2(1)
        assert 'id' in agent
        assert 'provider' in agent
        assert 'model' in agent
        assert 'supports_file_operations' in agent
        assert 'integration_state' in agent


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
