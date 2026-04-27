import sympy as sp


def _resolver_ecuacion(formula_str, var_str, valores=None):
    try:
        expr = sp.sympify(formula_str)
        var = sp.symbols(var_str)
        solutions = sp.solve(expr, var)
        print("\n Solucion analitica:")
        for sol in solutions:
            print("   " + str(var) + " = " + str(sol))
        if valores:
            subs_dict = {sp.symbols(k): v for k, v in valores.items()}
            num_sol = [sol.evalf(subs=subs_dict) for sol in solutions]
            unidad = "adim." if var_str == "Sc" else "horas" if var_str == "tc" else ""
            print("\n Solucion numerica:")
            for ns in num_sol:
                print("   " + str(var) + " = " + str(round(float(ns), 6)) + " " + unidad)
        return solutions
    except Exception as e:
        print("Error: " + str(e))
        return None


def menu_fisiografia():
    while True:
        print("\n" + "="*70)
        print(" MODULO DE FISIOGRAFIA DE CUENCAS - ARIETE")
        print("="*70)
        print("   1. Pendiente simplificada (Sc = H / Lc)")
        print("   2. Pendiente Taylor y Schwarz")
        print("   3. Tiempo de concentracion (Kirpich)")
        print("   0. Volver al menu principal")
        opcion = input("\n   Opcion: ").strip()
        if opcion == "0":
            break
        elif opcion == "1":
            H = float(input("   Desnivel total H (m): "))
            Lc = float(input("   Longitud del cauce Lc (m): "))
            _resolver_ecuacion("Sc - H / Lc", "Sc", {"H": H, "Lc": Lc})
        elif opcion == "2":
            Lc = float(input("   Longitud total Lc (m): "))
            n = int(input("   Numero de tramos: "))
            suma = 0.0
            for i in range(1, n + 1):
                li = float(input("     Longitud tramo " + str(i) + " (m): "))
                Si = float(input("     Pendiente tramo " + str(i) + " (adim): "))
                suma += li / (Si ** 0.5)
            _resolver_ecuacion("Sc - (Lc / s)**2", "Sc", {"Lc": Lc, "s": suma})
        elif opcion == "3":
            print("   Aviso: Lc en metros, resultado en horas.")
            Lc = float(input("   Longitud Lc (m): "))
            Sc = float(input("   Pendiente Sc (adim): "))
            _resolver_ecuacion("tc - 0.000325 * (Lc / Sc**0.5)**0.77", "tc", {"Lc": Lc, "Sc": Sc})
        else:
            print("   Opcion no valida.")
        input("\nPresiona Enter para continuar...")


if __name__ == "__main__":
    menu_fisiografia()
