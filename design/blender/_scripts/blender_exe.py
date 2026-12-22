# -*- coding: utf-8 -*-
"""Zentrale Stelle fuer den Blender-Pfad der Render-Pipeline.

Seit 2026-12-20 ist Blender 5.2 LTS der Standard (Updates bis Juli 2028).
Blender 4.2.3 bleibt als Rueckfall installiert; umschalten ohne Codeaenderung:

  PowerShell:  $env:VW_BLENDER = "C:\\Users\\Ufuk\\Claude Code\\Werkzeuge\\vw_blender\\blender-4.2.3-windows-x64\\blender.exe"
  Git Bash:    export VW_BLENDER='C:\\Users\\Ufuk\\Claude Code\\Werkzeuge\\vw_blender\\blender-4.2.3-windows-x64\\blender.exe'

Nur fuer Skripte, die Blender selbst starten (System-Python, z. B.
attack_frames_render.py). Skripte, die IN Blender laufen, brauchen den Pfad nicht.
"""
import os

DEFAULT = r"C:\Users\Ufuk\Claude Code\Werkzeuge\vw_blender\blender-5.2.6-windows-x64\blender.exe"
FALLBACK_42 = r"C:\Users\Ufuk\Claude Code\Werkzeuge\vw_blender\blender-4.2.3-windows-x64\blender.exe"

BLENDER = os.environ.get("VW_BLENDER") or DEFAULT

if not os.path.isfile(BLENDER):
    raise SystemExit(f"Blender nicht gefunden: {BLENDER} (VW_BLENDER pruefen)")
