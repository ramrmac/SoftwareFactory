"""Event System - Sistema de eventos para logging y auditoría."""

import json
from pathlib import Path
from typing import Dict, Any, Optional, Callable, List
from datetime import datetime

# Directorio LOGS configurable
LOGS_DIR = "LOGS"


class EventEmitter:
    """Emisor de eventos con persistencia en archivos JSON."""
    
    _instances: dict = {}
    log_dir: str
    
    def __init__(self, logs_dir: Optional[str] = None):
        self.log_dir = logs_dir or LOGS_DIR
        
        # Evitar múltiples instancias del mismo sistema
        key = id(self)
        
        if hasattr(EventEmitter, '_instance') and EventEmitter._instance is not None:
            return EventEmitter._instance
        
        self._active_event_handlers: List[Callable] = []
        self._events_log: List[Dict[str, Any]] = []
        
        Path(self.log_dir).mkdir(parents=True, exist_ok=True)
        
        # Cargar eventos log existentes si los hay
        self.load_events()
        
    @classmethod
    def get_instance(cls) -> 'EventEmitter':
        """Obtener instancia única del emisor de eventos."""
        key = id(EventEmitter())
        
        if hasattr(EventEmitter, '_instance'):
            return EventEmitter._instance
        
        event_emitter = EventEmitter()
        EventEmitter._instance = event_emitter
        
        return event_emitter
    
    def load_events(self):
        """Cargar eventos log de archivo existente."""
        log_file = Path(self.log_dir) / "events.json"
        
        if not log_file.exists():
            return
        
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                events_data = json.load(f)
            
            self._events_log = events_data.get('events', [])
        except (json.JSONDecodeError, IOError):
            pass
    
    def emit(self, event_type: str, data: Dict[str, Any]):
        """Emitir evento y notificar handlers registrados."""
        timestamp = datetime.now().isoformat()
        
        event_record = {
            'timestamp': timestamp,
            'event_type': event_type,
            'data': json.dumps(data),
            'raw_data': data
        }
        
        self._events_log.append(event_record)
        self.save_events_log()
        
        # Notificar handlers activos
        for handler in self._active_event_handlers:
            try:
                if callable(handler):
                    handler(event_type, data)
            except Exception as e:
                print(f"Error en handler de evento: {e}")
    
    def register_handler(self, handler: Callable):
        """Registrar handler para eventos."""
        self._active_event_handlers.append(handler)
