import math
import sympy as sp


def _resolver_ecuacion(formula_str, var_str, valores=None):
    try:
        expr = sp.sympify(formula_str, evaluate=False)
        var = sp.symbols(var_str)
        solutions = sp.solve(expr, var)
        print("\n Solucion analitica:")
        for sol in solutions:
            print("   " + str(var) + " = " + str(sol))
        if valores:
            subs_dict = {sp.symbols(k): v for k, v in valores.items()}
            num_sol = [sol.evalf(subs=subs_dict) for sol in solutions]
            print("\n Solucion numerica:")
            for ns in num_sol:
                print("   " + str(var) + " = " + str(round(float(ns), 4)))
        return solutions
    except Exception as e:
        print("Error: " + str(e))
        return None


def obtener_geometria():
    print("\n   Figura de la superficie sumergida:")
    print("   1. Rectangulo")
    print("   2. Circulo")
    print("   3. Triangulo")
    print("   4. Trapecio")
    opcion = input("   Elige figura (1-4): ").strip()
    if opcion == "1":
        b = float(input("   Ancho b (m): "))
        h = float(input("   Altura h (m): "))
        A = b * h
        I = (b * h**3) / 12
        nombre = "Rectangulo"
    elif opcion == "2":
        r = float(input("   Radio r (m): "))
        A = float(sp.pi * r**2)
        I = float(sp.pi * r**4 / 4)
        nombre = "Circulo"
    elif opcion == "3":
        b = float(input("   Base b (m): "))
        h = float(input("   Altura h (m): "))
        A = 0.5 * b * h
        I = (b * h**3) / 36
        nombre = "Triangulo"
    elif opcion == "4":
        b1 = float(input("   Base superior b1 (m): "))
        b2 = float(input("   Base inferior b2 (m): "))
        h = float(input("   Altura h (m): "))
        A = h * (b1 + b2) / 2
        I = (h**3 / 36) * (b1**2 + 4*b1*b2 + b2**2) / (b1 + b2)
        nombre = "Trapecio"
    else:
        print("Figura no valida. Se usara Rectangulo.")
        b = float(input("   Ancho b (m): "))
        h = float(input("   Altura h (m): "))
        A = b * h
        I = (b * h**3) / 12
        nombre = "Rectangulo"
    print("   -> Figura: " + nombre)
    print("   -> Area A = " + str(round(A, 4)) + " m2")
    print("   -> Inercia I = " + str(round(I, 6)) + " m4")
    return A, I, nombre


def menu_empuje_hidrostatico():
    while True:
        print("\n" + "="*70)
        print("         MODULO DE EMPUJE HIDROSTATICO - ARIETE")
        print("="*70)
        print("   1. Presion hidrostatica (P = gamma x h)")
        print("   2. Fuerza resultante (F = gamma x hc x A)")
        print("   3. Centro de presion (yp = hc + I/(hc x A))")
        print("   0. Volver al menu principal")
        opcion = input("\n   Opcion: ").strip()
        if opcion == "0":
            break
        try:
            gamma_str = input("\n   Peso especifico gamma (N/m3) [agua = 9810]: ").strip()
            gamma = float(gamma_str) if gamma_str else 9810.0
            print("   -> gamma = " + str(gamma) + " N/m3")
            if opcion == "1":
                h = float(input("   Profundidad h (m): "))
                _resolver_ecuacion("P - gamma * h", "P", {"gamma": gamma, "h": h})
            elif opcion == "2":
                hc = float(input("   Profundidad al centroide hc (m): "))
                A, I, figura = obtener_geometria()
                _resolver_ecuacion("F - gamma * hc * A", "F", {"gamma": gamma, "hc": hc, "A": A})
            elif opcion == "3":
                hc = float(input("   Profundidad al centroide hc (m): "))
                A, I, figura = obtener_geometria()
                _resolver_ecuacion("yp - hc - I / (hc * A)", "yp", {"hc": hc, "I": I, "A": A})
            else:
                print("   Opcion no valida.")
        except ValueError:
            print("   Error: Ingresa un valor numerico valido.")
        input("\nPresiona Enter para continuar...")


if __name__ == "__main__":
    menu_empuje_hidrostatico()