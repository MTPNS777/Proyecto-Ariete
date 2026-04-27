# ====================  main.py  ====================
"""
Menú principal del Proyecto Ariete
Versión optimizada para prototipo
- Import de fisiografía envuelto en try/except
- clear_screen mejorado con try/except
- Servidor web Flask integrado con detección correcta de variables compuestas
"""

import os
import threading

# IMPORTS CORREGIDOS (como antes)
from despeje.solver import menu_despeje_algebraico
from hidraulica.empuje import menu_empuje_hidrostatico

# 1. Import de fisiografía envuelto en try/except (no rompe si hay error)
try:
    from hidrologia.fisiografia import menu_fisiografia
except Exception as e:
    print(f"⚠️  Advertencia: No se pudo cargar fisiografia.py → {e}")
    def menu_fisiografia():
        print("\n🔨 Módulo de Fisiografía - EN DESARROLLO (error al importar)")
        input("\nPresiona Enter para continuar...")

def clear_screen():
    """2. clear_screen mejorado con try/except (nunca rompe)."""
    try:
        os.system('cls' if os.name == 'nt' else 'clear')
    except:
        pass  # En cualquier error solo ignora

def print_header():
    clear_screen()
    print("\n" + "═"*70)
    print(" "*25 + "PROYECTO ARIETE")
    print(" "*20 + "Ingeniería Civil")
    print("═"*70)
    print("Desarrollado como prototipo de tesis - Universidad Veracruzana\n")

# ==================== NUEVO: SERVIDOR WEB FLASK ====================
def iniciar_servidor_web():
    """Inicia el servidor Flask en un hilo separado."""
    from flask import Flask, render_template, request, jsonify
    from despeje.solver import resolver_despeje, obtener_variables_originales
    
    app = Flask(__name__)
    
    @app.route('/')
    def index():
        return render_template('solver.html')
    
    @app.route('/api/despejar', methods=['POST'])
    def api_despejar():
        data = request.get_json()
        ecuacion = data.get('ecuacion', '').strip()
        variable = data.get('variable', '').strip()
        
        if not ecuacion:
            return jsonify({'error': 'Ecuación vacía'}), 400
        
        # CASO 1: Solo detectar variables (variable vacía)
        if not variable:
            try:
                # Usamos la función auxiliar del solver que ya extrae variables correctamente
                variables = obtener_variables_originales(ecuacion)
                return jsonify({'variables': variables})
            except Exception as e:
                print(f"Error en detección: {e}")
                return jsonify({'error': str(e)}), 400
        
        # CASO 2: Despejar una variable específica
        resultado = resolver_despeje(ecuacion, variable)
        if not resultado.get('exito'):
            return jsonify({'error': resultado.get('error', 'Error en despeje')}), 400
        
        # Construir respuesta para la UI
        soluciones = []
        soluciones_analiticas = resultado.get('soluciones_analiticas', [])
        for i, sol_expr in enumerate(soluciones_analiticas):
            soluciones.append({
                'expresion': sol_expr,
                'latex': resultado.get('latex_solucion', sol_expr) if i == 0 else sol_expr,
                'decimal': resultado.get('resultado_numerico') if i == 0 and resultado.get('resultado_numerico') else None
            })
        
        # Obtener todas las variables originales (para los campos numéricos)
        todas_vars = obtener_variables_originales(ecuacion)
        
        return jsonify({
            'soluciones': soluciones,
            'variables': todas_vars,
            'num_soluciones': resultado.get('num_soluciones', 1)
        })
    
    @app.route('/api/calcular', methods=['POST'])
    def api_calcular():
        data = request.get_json()
        ecuacion = data.get('ecuacion', '').strip()
        variable = data.get('variable', '').strip()
        valores = data.get('valores', {})
        
        if not ecuacion or not variable:
            return jsonify({'error': 'Faltan datos'}), 400
        
        # Convertir valores a float
        try:
            valores_float = {k: float(v) for k, v in valores.items()}
        except ValueError:
            return jsonify({'error': 'Valores numéricos inválidos'}), 400
        
        resultado = resolver_despeje(ecuacion, variable, valores_float)
        if not resultado.get('exito'):
            return jsonify({'error': resultado.get('error', 'Error en cálculo')}), 400
        
        num_resultado = resultado.get('resultado_numerico')
        if num_resultado is None:
            if resultado.get('error_matematico'):
                return jsonify({'error': resultado.get('mensaje_error', 'División por cero o resultado inválido')}), 400
            return jsonify({'error': 'No se pudo calcular (resultado complejo o inválido)'}), 400
        
        return jsonify({
            'resultado': num_resultado,
            'variable': variable
        })
    
    # Ejecutar el servidor en localhost:5000
    app.run(debug=False, host='127.0.0.1', port=5000, use_reloader=False)

# ====================== MENÚ PRINCIPAL ======================
def main_menu():
    while True:
        print_header()
        
        print(" " + "═"*68)
        print("   MENÚ PRINCIPAL")
        print(" " + "═"*68)
        
        print("   1. Motor de Despeje Algebraico (Solver) - Consola")
        print("   2. Módulo de Hidráulica → Empuje Hidrostático")
        print("   3. Módulo de Fisiografía de Cuencas     [LISTO]")
        print("   4. Módulo de Hidrología (próximos)      [EN DESARROLLO]")
        print("   5. 🌐 INTERFAZ WEB (Abrir en navegador)  [NUEVO]")
        print("   6. Información del Proyecto")
        print("   0. Salir")
        
        print(" " + "─"*68)
        
        opcion = input("\n   Selecciona una opción (0-6): ").strip()
        
        if opcion == "1":
            menu_despeje_algebraico()
            input("\nPresiona Enter para volver al menú principal...")
            
        elif opcion == "2":
            menu_empuje_hidrostatico()
            input("\nPresiona Enter para volver al menú principal...")
            
        elif opcion == "3":
            menu_fisiografia()
            input("\nPresiona Enter para volver al menú principal...")
            
        elif opcion == "4":
            print("\n🔨 Módulo de Hidrología - EN DESARROLLO")
            print("   Próximamente: climatologia.py, escurrimiento.py, etc.")
            input("\nPresiona Enter para continuar...")
        
        elif opcion == "5":
            print("\n🌐 Iniciando servidor web...")
            print("   Abre tu navegador en: http://127.0.0.1:5000")
            print("   Presiona Ctrl+C en la terminal para detener el servidor")
            print("   ⚠️  El menú quedará congelado hasta que cierres el servidor")
            print("\n   ¿Quieres iniciar el servidor web? (s/n): ", end="")
            confirm = input().strip().lower()
            if confirm == 's':
                try:
                    iniciar_servidor_web()
                except KeyboardInterrupt:
                    print("\n\n✅ Servidor web detenido. Volviendo al menú...")
                except Exception as e:
                    print(f"\n❌ Error al iniciar servidor: {e}")
                    input("Presiona Enter para continuar...")
            else:
                print("   Cancelado.")
                input("Presiona Enter para continuar...")
            
        elif opcion == "6":
            print("\n" + "─"*68)
            print("Proyecto Ariete")
            print("Herramienta gratuita para ingeniería civil enfocada en zonas rurales")
            print("y entornos académicos de la Universidad Veracruzana.")
            print("\nEstado actual del prototipo:")
            print("   • Motor algebraico → Completo y robusto")
            print("   • Hidráulica (empuje) → Completo")
            print("   • Fisiografía → Completo")
            print("   • Interfaz Web → Integrada")
            print("   • Hidrología completa → En implementación")
            print("─"*68)
            input("\nPresiona Enter para continuar...")
            
        elif opcion == "0":
            print("\n👋 Gracias por usar Proyecto Ariete. ¡Éxito en la presentación mañana!")
            break
            
        else:
            print("\n❌ Opción no válida. Intenta de nuevo.")
            input("Presiona Enter para continuar...")


if __name__ == "__main__":
    main_menu()