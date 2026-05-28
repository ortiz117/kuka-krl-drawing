# Kuka KRL Drawing - Planificación de Movimientos

**TecNM - ITESS (Instituto Tecnológico Superior de Salvatierra)**
*Práctica Final: Kuka Drawing*

## Objetivo
Usar el lenguaje KRL de KUKA para "dibujar un rostro humano" utilizando un planificador de movimientos. El objetivo principal es generar una trayectoria continua que utilice la menor cantidad de trazos posibles.

**Robot utilizado:** KUKA KR 6 R900 sixx (Agilus)
**Docente:** Francisco Javier Montecillo Puente

## Tecnologías y Herramientas
* **Python 3.x** (OpenCV y NumPy para la extracción de bordes del rostro).
* **RoboDK** (Simulación cinemática y post-procesamiento a código KRL).
* **VS Code** (Entorno de desarrollo).

## Configuración del Entorno (Setup)

Sigue estos pasos para preparar el entorno de desarrollo local:

1. **Clonar el repositorio:**
   ```bash
   git clone https://github.com/ortiz117/kuka-krl-drawing.git
   cd kuka-krl-drawing
    ```
2. **Crear el entorno virtual:**
    ```bash
   python -m venv venv
    ```
3. **Activar el entorno virtual:**
   ### Windows
   ```bash
   .\venv\Scripts\activate
    ```
   ### Linux
    ```bash
   source venv/bin/activate
    ```
4. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
    ```
5. **Correr la clase principal:**
   ```bash
   python src/procesador_imagen.py
    ```
6. **Abrir RoboDK y abir el siguiente archivo:**
   ```bash
   krl_output/dibujo_rostro.src
    ```
7. **Ejecutar la simulacion**
![Texto alternativo](assets/Simulacion.gif)
