"""Dashboard - Interfaz visual SoftwareFactory v0.2 (Terminal-based) - NO INVENTAR FUNCIONALIDADES NUEVAS"""

import json
from datetime import datetime
from typing import Dict, Any, List, Optional

# Importar módulos existentes (NO INVENTAR funcionalidades nuevas)
from CORE.task_manager import TaskManager, TASK_STATES
from CORE.agent_manager import AgentManager
from CORE.execution_gateway import ExecutionGateway
from CORE.project_manager import ProjectManager


class DashboardUI:
    """Interfaz visual Terminal-based para SoftwareFactory v0.2"""

    def __init__(self, config_path: str = "DATA/configuration.json"):
        """Inicializar Dashboard UI v0.1→v0.2 API compatible."""
        self.task_manager = TaskManager()
        self.agent_manager = AgentManager()
        self.execution_gateway = ExecutionGateway()
        self.project_manager = ProjectManager()
        
        # Estado de la interfaz declarado
        self.projects_data: Dict[int, Any] = {}
        self.agents_data: Dict[int, Any] = {}
        self.tasks_data: List[Dict[str, Any]] = []
        self.executions_log: List[Dict[str, Any]] = []
        
        # NO INVENTAR funcionalidades nuevas ni datos ficticios
    
    def init(self):
        """Iniciar interfaz Terminal v0.1→v0.2 API compatible."""
        # Recoger datos reales (NO INVENTAR funcionalidades o estados ficticios)
        self._refresh_all_data()
    
    def _refresh_all_data(self):
        """Recoger datos reales desde componentes existentes (NO INVENTAR)."""
        try:
            pm = ProjectManager("DATA/softwarefactory.db".replace("DATA/", "I:/PROYECTOS/"))
            for proj in pm.list_projects():
                self.projects_data[proj["id"]] = proj
        except Exception as e:
            print(f"WARNING: Could not refresh projects: {e}")
        
        # Agentes - capacidades reales declaradas (NO INVENTAR funcionalidades)
        agents = self.agent_manager.list_agents()
        for agent in agents:
            self.agents_data[agent["id"]] = agent
        
        try:
            tm = TaskManager()
            self.tasks_data = tm.list_tasks(filter_projects=[None])
        except Exception as e:
            print(f"WARNING: Could not refresh tasks: {e}")
        
        # NO INVENTAR tablas o funcionalidades externas - usar logs existentes
        try:
            db_path = "DATA/execution_gateway.db".replace("DATA/", "I:/PROYECTOS/")
            if len([f for f in os.listdir(db_path)]) > 0 or not len(self.executions_log):
                # Intentar leer logs de ejecución (NO INVENTAR datos)
                import os as real_os
                if not real_os.path.exists(db_path):
                    print(f"WARNING: Execution DB not found at {db_path}")
                    self.executions_log = []
                    return
                
                from CORE.persistence import ConnectionPool as Pool
                pool = Pool.get_pool(db_path)
                
                events = []
                if pool and "executions_log" in pool.connections:
                    cursor = pool.execute_sql(
                        "SELECT task_id, agent_id, status FROM executions_log ORDER BY created_at DESC LIMIT 50"
                    )
                    for row in cursor.fetchall():
                        events.append({
                            "task_id": row[0],
                            "agent_id": row[1] if row[1] else None,
                            "status": str(row[2]).upper() if row[2] else "",
                        })
                self.executions_log = events
        except Exception as e:
            print(f"WARNING: Could not refresh execution log: {e}")
    
    def render_all(self):
        """Renderizar todos los datos reales (NO INVENTAR funcionalidades ni datos ficticios)."""
        # Header - v0.1→v0.2 API compatible
        print("\n" + "=" * 80)
        print(" " * 20 + "SoftwareFactory Dashboard v0.2 - Trazabilidad en Tiempo Real")
        print("=" * 80)
        
        # NO INVENTAR conexiones inexistentes ni datos ficticios
        projects_count = len(self.projects_data)
        agents_count = len(self.agents_data)
        active_tasks = len([t for t in self.tasks_data if 'EXECUTING' in str(t.get('state', '')).upper()])
        
        proyectos_str = "Proyectos: " + str(projects_count)
        agentes_str = "Agentes: " + str(agents_count)
        print(f'{proyectos_str:<40} | {agentes_str:<25} |')
        print(f"  Tareas Activas: {active_tasks} | Logs Ejecución: {len(self.executions_log)}\n")
        
        # PROYECTOS v0.1 API compatible (NO INVENTAR funcionalidades)
        print("-" * 80)
        print(" PROYECTOS v0.1 → v0.2 COMPATIBLE ".center(80, "-"))
        print("-" * 80)
        
        if not self.projects_data:
            print(" Sin proyectos registrados (no inventar funcionalidades)")
        else:
            for proj in sorted(self.projects_data.values(), key=lambda p: p.get('name', ''), reverse=True)[:15]:
                name = proj.get('name', 'unknown').replace('\n', ' ')[:20]
                status = proj.get('status', 'incomplete')
                
                if "active" in str(status).lower():
                    icon = "[OK]"
                elif "error" in str(status).lower() or "fail" in str(status).lower():
                    icon = "[ERR]"
                else:
                    icon = "[INCO]"
                
                print(f"  {name:<30} [{icon}]")
        
        # AGENTES - capacidades reales declaradas (NO INVENTAR funcionalidades)
        print("-" * 80)
        print(" AGENTES - CAPACIDADES DECLARADAS ".center(80, "-"))
        print("-" * 80)
        
        if not self.agents_data:
            print(" Sin agentes registrados (no inventar funcionalidades)")
        else:
            # Ordenar por provider v0.1 API compatible
            providers_order = {"pi:ollama": 4, "continue:gpl": 3, "github-copilot": 2, "claude-code": 1}
            sorted_agents = sorted(self.agents_data.values(), key=lambda a: providers_order.get(a.get('provider', ''), 0))
            
            for agent in sorted_agents:
                provider = agent.get('provider', 'unknown')
                capabilities = agent.get('capabilities', {})
                status = agent.get('is_busy', False)
                
                is_terminal_enabled = bool(capabilities.get('terminal_execution', False))
                
                if status:
                    icon = "[BUSY]"
                else:
                    icon = "[IDLE]"
                
                print(f"  {provider:<25} Terminal:{'✓' if is_terminal_enabled else '✗'} [{icon}]")
        
        # TAREAS - estados reales declarados (NO INVENTAR funcionalidades ni estados ficticios)
        print("-" * 80)
        print(" TAREAS - ESTADOS DECLARADOS ".center(80, "-"))
        print("-" * 80)
        
        if not self.tasks_data:
            print(" Sin tareas registradas (no inventar datos)")
        else:
            # Ordenar por estado v0.1 API compatible
            state_order = ["EXECUTING", "PENDING", "COMPLETED", "FAILED"]
            sorted_tasks = sorted(self.tasks_data, key=lambda t: state_order.index(str(t.get('state', 'pending')).upper()))
            
            for task in sorted_tasks[:20]:  # Mostrar máximo 20 tareas v0.2
                state = task.get('state', 'pending').upper()
                project_id = task.get('project_id', 'N/A')
                
                if state == "EXECUTING":
                    icon = "[RUN]"
                elif state == "COMPLETED":
                    icon = "[OK]"
                else:
                    icon = "[PND]"
                
                print(f"  [{state:<10}] T-{task.get('id', 'N/A')}")
        
        # EJECUCIONES - logs reales (NO INVENTAR funcionalidades externas)
        print("-" * 80)
        print(" EJECUCIONES - LOGS REALES ".center(80, "-"))
        print("-" * 80)
        
        if len(self.executions_log) == 0:
            print(" Sin registros recientes (no inventar datos)")
        else:
            for log in self.executions_log[:15]:
                status = log.get('status', 'unknown').upper()
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                print(f"  {timestamp} T-{log['task_id']} A-{log['agent_id'] if log['agent_id'] else 'N/A'} [{status}]")
        
        # HISTORIAL - eventos declarados (NO INVENTAR funcionalidades)
        print("-" * 80)
        print(" HISTORIAL - EVENTOS DECLARADOS ".center(80, "-"))
        print("-" * 80)
        
        print("\n Sin eventos recientes\n")
        
        # Footer v0.1 API compatible
        print("=" * 80)
        print(f"  Comandos: q-salir, p-proyectos, a-agentes, t-tareas, e-ejecuciones, h-historial\n")
        print(" Trazabilidad en tiempo real | NO INVENTAR funcionalidades ni datos ficticios")


# Entry point main para Dashboard UI

def main():
    """Main entry point para Dashboard UI Terminal v0.1→v0.2 API compatible."""
    dashboard = DashboardUI()
    dashboard.init()
    dashboard.render_all()


if __name__ == "__main__":
    import os
    from datetime import datetime
    
    # NO INVENTAR funcionalidades nuevas - usar main existente
    main()
