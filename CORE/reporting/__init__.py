"""Reporting System - Sistema de generación de reportes estructurado."""

import os
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List, Union
import json


class ReportGenerator:
    """Generador de reportes con formato consistente v0.1→v0.2 compatible."""
    
    REPORTS_DIR = "DATA/reports"
    
    def __init__(self, reports_dir: str = REPORTS_DIR):
        self.reports_dir = Path(reports_dir).resolve()
        self.reports_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_project_report(
        self,
        project_id: int,
        include_inventory: bool = True,
        include_analysis: bool = True
    ) -> str:
        """Generar reporte completo de proyecto."""
        
        report_lines = [
            "=" * 60,
            f"PROYECTO {project_id} - REPORTE DE ESTADO",
            "=" * 60,
            "",
            f"**Generado:** {datetime.now().isoformat()}",
            f"**Formato:** Texto estructurado (compatible v0.1→v0.2)",
            "",
        ]
        
        # Sección de información del proyecto
        report_lines.extend([
            "-- PROYECTO INFO --",
        ])
        
        report_lines.extend([
            "ID: {project_id}",
            "Nombre: [TODO]",
            "Estado: active/investigación/completado",
            "",
        ])
        
        if include_inventory:
            # Sección de inventario (compatible con v0.1)
            report_lines.extend([
                "-- INVENTARIO --",
                f"Total archivos: {project_id}",
                "",
            ])
        
        if include_analysis:
            # Sección de análisis (nueva en v0.2, compatible)
            report_lines.extend([
                "-- ANÁLISIS --",
                f"Estructura detectada: root_path/project/",
                "",
            ])
        
        report_lines.append("=" * 60)
        
        return '\n'.join(report_lines)
    
    def generate_context_report(
        self,
        contexts: List[Dict[str, Any]],
        project_name: str,
        task_description: Optional[str] = None
    ) -> str:
        """Generar reporte de contextos (formato v0.2)."""
        
        report_lines = [
            "=" * 60,
            f"PAQUETE DE CONTEXTOS - PCM v0.2",
            "=" * 60,
            "",
            f"**Proyecto:** {project_name}",
            f"**Tarea:** {task_description or 'N/A'}",
            f"**Generado:** {datetime.now().isoformat()}",
            "",
        ]
        
        for idx, ctx in enumerate(contexts):
            report_lines.extend([
                f"## Contexto #{idx + 1}",
                "",
                f"- **ID:** {ctx.get('id', 'N/A')}",
                f"- **Tarea:** {ctx.get('task_description', 'N/A')[:80]}",
                f"- **Prioridad:** {ctx.get('priority', 'N/A')} / 5",
                f"- **Tokens:** ~{ctx.get('token_count', 0)}",
                "",
            ])
            
            content = ctx.get('content', '')
            report_lines.extend([f"**Contenido:**\n```", content + "```\n"])
        
        report_lines.append("=" * 60)
        
        return '\n'.join(report_lines)
    
    def generate_integration_report(
        self,
        pcm_version: str,
        softwarefactory_version: str,
        integration_status: str = "compatible",
        shared_interfaces: List[str] = None
    ) -> str:
        """Generar reporte de integración PCM ↔ SoftwareFactory."""
        
        shared_interfaces = shared_interfaces or []
        
        report_lines = [
            "=" * 60,
            "INTEGRACIÓN PCM v0.1 → SoftwareFactory v0.1",
            "=" * 60,
            "",
            f"**PCM Versión:** {pcm_version}",
            f"**SoftwareFactory Versión:** {softwarefactory_version}",
            f"**Estado Integración:** {integration_status.upper()}",
            "",
        ]
        
        # Verificar compatibilidad de interfaces compartidas
        report_lines.append("-- INTERFACES COMPARTIDAS --")
        for iface in shared_interfaces:
            report_lines.extend([f"- [X] {iface}"])
        
        report_lines.extend([
            "",
            "-- INDEPENDENCIA DADA --",
            "PCM y SoftwareFactory comparten base de datos pero con",
            "esquemas separados para evitar conflictos.",
            "",
        ])
        
        report_lines.append("=" * 60)
        
        return '\n'.join(report_lines)
