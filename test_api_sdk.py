"""
Ejemplo de ejecución de código usando API SDK en Python
Este ejemplo demuestra cómo usar la API de SoftwareFactory para ejecutar tareas
con diferentes configuraciones y proveedores.

Nota: Este archivo es una demostración del SDK - no contiene funcionalidad completa.
"""

import os
from core import execute_code, execute_task


def run_example():
    """Ejemplo de ejecución con API SDK Python"""
    
    # Ejemplo 1: Configuración básica
    print("=" * 50)
    print("EJEMPLO 1 - Configuración Básica")
    print("=" * 50)
    
    config = {
        "provider": "ollama",
        "model": "llama3.2:1b",
        "context_tokens": 8192,
        "temperature": 0.7,
        "max_tokens": 2048
    }
    
    # Ejecución con parámetros configurados
    result = execute_code(
        provider=config["provider"],
        model=config["model"],
        code="print('Hello from SDK Example')",
        **config
    )
    
    print(f"Result: {result}")
    
    # Ejemplo 2: Ejecución de tarea compleja
    print("\n" + "=" * 50)
    print("EJEMPLO 2 - Ejecución de Tarea Compleja")
    print("=" * 50)
    
    task = {
        "name": "test-api-sdk-task",
        "provider": "ollama",
        "model": "llama3.2:1b",
        "prompt": """
Analyze the following code and explain its purpose:

import os
print("API SDK Example executed")

What programming language is being used? What does the print statement do?
"""
    }
    
    result = execute_task(**task)
    print(f"Result: {result}")


if __name__ == "__main__":
    run_example()
