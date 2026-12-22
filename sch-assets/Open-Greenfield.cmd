@echo off
"%ProgramFiles%\Blender Foundation\Blender 5.2\blender.exe" --start-console "%~dp0Greenfield-Exterior.blend" --python "%~dp0school-management-system\tools\campus\exterior_tour.py"
