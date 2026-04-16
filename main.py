import customtkinter as ctk
from src.views.login_view import LoginView
import os
from dotenv import load_dotenv
import threading

def main():
    # Carrega variáveis de ambiente
    load_dotenv()
    
    # Configuração do tema
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    
    # Ícone da aplicação (otimizado)
    try:
        import ctypes
        myappid = 'finassist.pro.app.v1'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass

    # Cria a janela principal
    root = ctk.CTk()
    root.title("Fin-Assist PRO")
    root.geometry("1200x800")
    
    # Ícone simplificado
    try:
        from PIL import Image, ImageTk
        base_dir = os.path.dirname(os.path.abspath(__file__))
        assets_dir = os.path.join(base_dir, "src", "assets")
        ico_path = os.path.join(assets_dir, "favicon.ico")
        png_path = os.path.join(assets_dir, "logo-icon.png")
        
        if os.name == 'nt' and os.path.exists(ico_path):
            root.iconbitmap(ico_path)
        elif os.name != 'nt' and os.path.exists(png_path):
            img = ImageTk.PhotoImage(Image.open(png_path))
            root.wm_iconphoto(False, img)
    except Exception as e:
        print(f"Aviso: Ícone não carregado - {e}")
    
    # Inicia com a tela de login (sem threading para evitar travamentos)
    try:
        login_view = LoginView(root)
        login_view.pack(fill="both", expand=True)
        
        # Otimização: reduz updates desnecessários
        root.update_idletasks()
        
        root.mainloop()
        
    except Exception as e:
        print(f"Erro na aplicação: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()