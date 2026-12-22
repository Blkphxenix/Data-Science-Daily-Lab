"""Práctica Unidad 3 - Verificación de la variable de entorno de Python en Windows."""
import os
import platform
import sys

print("¡Hola, mundo! Python se ejecuta correctamente desde la variable PATH.")
print(f"Versión de Python : {platform.python_version()}")
print(f"Ejecutable        : {sys.executable}")
print(f"Sistema operativo : {platform.system()} {platform.release()}")
print(f"Directorio actual : {os.getcwd()}")
