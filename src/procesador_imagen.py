import cv2
import numpy as np
import os

def generar_krl_industrial(contornos, archivo_krl, img_ancho, img_alto):
    print("\nGenerando codigo KRL...")

    # --------------------------------------------------------------------------
    # TAMANIO DEL DIBUJO
    # --------------------------------------------------------------------------
    # Este valor define el lado mas largo del dibujo en milimetros.
    # El lado corto se escala automaticamente para mantener proporciones.
    #
    # Ejemplos de referencia:
    #   140.0 mm -> hoja carta recortada, dibujo pequenio
    #   240.0 mm -> aproximadamente una hoja carta completa (recomendado)
    #   297.0 mm -> hoja A4 completa
    #
    # Si el robot no alcanza todos los puntos, reducir este valor.
    # Si el dibujo sale muy chico en la hoja, aumentarlo.
    # --------------------------------------------------------------------------
    tamano_maximo_mm = 240.0

    escala = tamano_maximo_mm / max(img_ancho, img_alto)

    # --------------------------------------------------------------------------
    # POSICION DEL DIBUJO EN LA MESA (EJES X y Y)
    # --------------------------------------------------------------------------
    # offset_x: distancia en mm desde la base del robot hasta el borde izquierdo
    # del dibujo, medida sobre el eje X del robot.
    #
    # Para un KUKA KR6 R900, el alcance maximo es ~900 mm.
    # Con offset_x = 450 el dibujo queda justo a la mitad del alcance,
    # que es donde el robot trabaja con mas precision y menos esfuerzo.
    #
    # Si el robot no llega al papel: reducir offset_x (acercar la hoja).
    # Si el robot choca con algo antes: aumentar offset_x (alejar la hoja).
    #
    # offset_y centra el dibujo sobre el eje Y del robot (Y=0).
    # No es necesario modificarlo salvo que la hoja este desplazada lateralmente.
    # --------------------------------------------------------------------------
    ancho_dibujo = img_ancho * escala
    alto_dibujo  = img_alto  * escala

    offset_x = 450.0
    offset_y = -(alto_dibujo / 2.0)

    # --------------------------------------------------------------------------
    # ALTURAS DE TRABAJO (EJE Z)
    # --------------------------------------------------------------------------
    # z_mesa: altura de la superficie del papel respecto al $BASE del robot, en mm.
    # Si el robot tiene la base a nivel del suelo y la mesa mide 800 mm de alto,
    # este valor debe ser 800.0.
    # Con z_mesa = 0.0 se asume que la mesa esta exactamente al nivel del $BASE.
    #
    # z_seguro: altura a la que el robot viaja entre trazos (sin tocar el papel).
    # 50 mm de clearance es suficiente para una hoja plana.
    # Si hay objetos en la mesa, aumentar este valor para evitar colisiones.
    #
    # z_dibujo: altura a la que la pluma toca el papel.
    # Con z_mesa = 0.0 este valor queda en 0.0.
    # Si la pluma no llega al papel o lo presiona demasiado,
    # ajustar el largo de la pluma en $TOOL (ver mas abajo) en lugar de este valor.
    # --------------------------------------------------------------------------
    z_mesa   = 0.0
    z_seguro = z_mesa + 50.0
    z_dibujo = z_mesa + 0.0

    # --------------------------------------------------------------------------
    # ORIENTACION DE LA MUNECA (ANGULOS DE EULER EN KRL)
    # --------------------------------------------------------------------------
    # Estos tres angulos definen hacia donde apunta la pluma.
    # En KRL se usan angulos de Euler con convenio ZYX desde el TCP:
    #
    #   A = rotacion alrededor del eje Z de la herramienta (giro en plano XY)
    #   B = rotacion alrededor del eje Y de la herramienta (inclinacion)
    #   C = rotacion alrededor del eje X de la herramienta (cabeceo)
    #
    # Con A=0, B=180, C=0 la pluma apunta verticalmente hacia abajo,
    # perpendicular a la mesa. Esto es lo correcto para dibujar.
    #
    # NO modificar estos valores a menos que se quiera dibujar en una
    # superficie inclinada. Cambiar B a cualquier valor distinto de 180
    # inclinara la pluma y el robot no podra resolver la cinematica inversa
    # para la mayoria de los puntos del dibujo.
    # --------------------------------------------------------------------------
    ang_A, ang_B, ang_C = 0.0, 180.0, 0.0

    trazos = 0

    with open(archivo_krl, 'w') as f:
        f.write("DEF dibujo_rostro()\n")
        f.write("BAS (#INITMOV,0)\n\n")

        # ----------------------------------------------------------------------
        # CONFIGURACION DE LA HERRAMIENTA ($TOOL)
        # ----------------------------------------------------------------------
        # $TOOL le dice al robot donde esta la punta de la pluma relativo al flange.
        # Z 150.0 significa que la pluma mide 150 mm desde el centro del flange
        # hasta la punta.
        #
        # Si se cambia la pluma por una mas larga o corta, modificar solo el valor Z.
        # Ejemplo: pluma de 200 mm -> Z 200.0
        #
        # Si Z es incorrecto, el robot calculara mal la altura y la pluma
        # presionara demasiado el papel o no lo alcanzara.
        # ----------------------------------------------------------------------
        f.write("; Configuracion de la pluma (modificar Z si cambia el largo de la pluma)\n")
        f.write("$TOOL = {X 0.0, Y 0.0, Z 150.0, A 0.0, B 0.0, C 0.0}\n")
        f.write("$BASE = {X 0.0, Y 0.0, Z 0.0, A 0.0, B 0.0, C 0.0}\n\n")

        # ----------------------------------------------------------------------
        # VELOCIDADES DE OPERACION
        # ----------------------------------------------------------------------
        # BAS(#VEL_PTP, X): velocidad de los movimientos por el aire, en porcentaje
        # de la velocidad maxima del robot. Afecta solo a los movimientos PTP
        # (cuando el robot levanta la pluma y se mueve al siguiente trazo).
        # Rango valido: 1 a 100. Para pruebas usar 5, para produccion hasta 30.
        #
        # $VEL.CP: velocidad de los movimientos de dibujo en metros por segundo.
        # Afecta directamente la calidad del trazo: muy rapido produce lineas
        # irregulares, muy lento hace el dibujo completo muy tardado.
        # Rango recomendado: 0.005 (muy lento/preciso) a 0.05 (rapido).
        # Para simulacion en RoboDK usar 0.005, para robot real usar 0.02.
        # ----------------------------------------------------------------------
        f.write("; Velocidades de seguridad para pruebas\n")
        f.write("BAS(#VEL_PTP, 5)\n")
        f.write("$VEL.CP = 0.01\n\n")

        # ----------------------------------------------------------------------
        # POSICION HOME
        # ----------------------------------------------------------------------
        # Esta posicion se usa al inicio y al final del programa.
        # Los valores de articulacion estan elegidos para que el robot quede
        # con la pluma apuntando hacia abajo y el brazo en una postura segura.
        #
        # A5 = 90 es obligatorio. Si A5 = 0 con B = 180 en los puntos cartesianos,
        # el robot entra en singularidad de muneca (A4, A5 y A6 se alinean)
        # y no puede resolver el movimiento.
        # ----------------------------------------------------------------------
        f.write("; Posicion home con pluma apuntando hacia abajo\n")
        f.write("PTP {A1 0, A2 -90, A3 90, A4 0, A5 90, A6 0}\n\n")

        for contorno in contornos:
            trazos += 1
            f.write(f"; --- TRAZO {trazos} ---\n")

            pt_ini = contorno[0][0]

            # Conversion de coordenadas de imagen a coordenadas del robot.
            # En la imagen el eje Y crece hacia abajo; en el robot crece hacia arriba.
            # Se invierte Y para que el dibujo no salga espejado verticalmente en la mesa.
            x_ini = offset_x + (pt_ini[0] * escala)
            y_ini = offset_y + ((img_alto - pt_ini[1]) * escala)

            # Movimiento rapido al punto de inicio a altura segura (sin contacto)
            f.write(f"PTP {{X {x_ini:.2f}, Y {y_ini:.2f}, Z {z_seguro:.2f}, "
                    f"A {ang_A:.1f}, B {ang_B:.1f}, C {ang_C:.1f}}}\n")

            # Bajada lineal hasta el papel manteniendo orientacion vertical
            f.write(f"LIN {{X {x_ini:.2f}, Y {y_ini:.2f}, Z {z_dibujo:.2f}, "
                    f"A {ang_A:.1f}, B {ang_B:.1f}, C {ang_C:.1f}}}\n")

            # Recorrido del contorno punto a punto sobre el papel
            for punto in contorno[1:]:
                pt = punto[0]
                x_pt = offset_x + (pt[0] * escala)
                y_pt = offset_y + ((img_alto - pt[1]) * escala)
                f.write(f"LIN {{X {x_pt:.2f}, Y {y_pt:.2f}, Z {z_dibujo:.2f}, "
                        f"A {ang_A:.1f}, B {ang_B:.1f}, C {ang_C:.1f}}}\n")

            # Subida al terminar el trazo para moverse sin rozar el papel
            ultimo_pt = contorno[-1][0]
            x_fin = offset_x + (ultimo_pt[0] * escala)
            y_fin = offset_y + ((img_alto - ultimo_pt[1]) * escala)
            f.write(f"LIN {{X {x_fin:.2f}, Y {y_fin:.2f}, Z {z_seguro:.2f}, "
                    f"A {ang_A:.1f}, B {ang_B:.1f}, C {ang_C:.1f}}}\n\n")

        f.write("; Fin del programa, regreso a home\n")
        f.write("PTP {A1 0, A2 -90, A3 90, A4 0, A5 90, A6 0}\n")
        f.write("END\n")

    print(f"Generados {trazos} trazos.")
    print(f"Dimensiones estimadas del dibujo: {ancho_dibujo:.1f}mm x {alto_dibujo:.1f}mm")
    print(f"Archivo KRL listo: {archivo_krl}")


def procesar_rostro(img_path, png_out, krl_out):
    img = cv2.imread(img_path)
    if img is None:
        print(f"Error: No se encontro la imagen en la ruta: {img_path}")
        return

    img_alto, img_ancho = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # --------------------------------------------------------------------------
    # AJUSTES PARA REDUCIR CANTIDAD DE TRAZOS Y SIMPLIFICAR EL DIBUJO
    # --------------------------------------------------------------------------
    # 1. BLUR (Suavizado):
    # Aumentar este valor borra detalles menores antes de detectar los bordes.
    # Cambiar (3, 3) a (7, 7) o (9, 9) hara que se ignoren pecas, texturas del pelo
    # o lineas tenues, reduciendo significativamente la cantidad de trazos finales.
    # --------------------------------------------------------------------------
    blur = cv2.GaussianBlur(gray, (5, 5), 0)

    # --------------------------------------------------------------------------
    # 2. CANNY (Deteccion de bordes):
    # Canny usa dos umbrales. Subir ambos numeros hace que solo las lineas mas
    # fuertes y definidas sobrevivan.
    # Cambiar (40, 120) a (80, 200) para un dibujo tipo "line art" mas minimalista.
    # --------------------------------------------------------------------------
    bordes = cv2.Canny(blur, 60, 150)
    cv2.imwrite(png_out, bordes)
    contornos, _ = cv2.findContours(bordes, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

    contornos_simplificados = []
    for contorno in contornos:
        # ----------------------------------------------------------------------
        # 3. FILTRO DE LONGITUD (Eliminacion de ruido):
        # Aumentar este numero elimina todos los trazos que sean muy cortos.
        # Si esta en 30, dibuja detalles. Si lo suben a 100 o 150, solo dibujara
        # el contorno principal de la cara, el contorno del pelo y lineas largas,
        # bajando muchisimo el numero total de movimientos.
        # ----------------------------------------------------------------------
        if len(contorno) > 50:

            # ------------------------------------------------------------------
            # 4. SIMPLIFICACION DE PUNTOS (Algoritmo Douglas-Peucker):
            # epsilon dicta cuantos puntos se usan para formar una curva.
            # 0.01 = curva perfecta (miles de movimientos LIN).
            # 0.05 = curva simplificada (decenas de movimientos LIN).
            # Aumentar este valor reduce drasticamente el peso del archivo .src
            # ------------------------------------------------------------------
            epsilon = 0.02 * cv2.arcLength(contorno, False)
            approx = cv2.approxPolyDP(contorno, epsilon, False)

            if len(approx) > 2:
                contornos_simplificados.append(approx)

    print(f"Resolucion: {img_ancho}x{img_alto} px | Total de contornos a dibujar: {len(contornos_simplificados)}")
    generar_krl_industrial(contornos_simplificados, krl_out, img_ancho, img_alto)


if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    os.makedirs("krl_output", exist_ok=True)
    procesar_rostro(
        "assets/rostro_original.jpg",
        "assets/rostro_bordes.png",
        "krl_output/dibujo_rostro.src"
    )