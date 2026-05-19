try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from src.cli import main

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[!] Operación cancelada por el usuario.")
    except Exception as e:
        print(f"\n[!] Ocurrió un error inesperado: {e}")
