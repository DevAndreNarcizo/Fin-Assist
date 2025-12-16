import customtkinter as ctk
from src.views.login_view import LoginView
# from src.database.database import init_db
import os
from dotenv import load_dotenv

def main():
    # Carrega variáveis de ambiente
    load_dotenv()
    
    # Configuração do tema
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    
    # Inicializa o banco de dados
    # init_db() # Removido: Usando Supabase
    pass
    
    # Inicia com a tela de login
    # Necessário para o ícone aparecer na barra de tarefas do Windows
    try:
        import ctypes
        myappid = 'finassist.pro.app.v1' # string arbitraria
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass

    # Cria a janela principal
    root = ctk.CTk()
    root.title("Fin-Assist PRO")
    root.geometry("1200x800")
    
    try:
        from PIL import Image, ImageTk
        # Caminho relativo para assets
        base_dir = os.path.dirname(os.path.abspath(__file__))
        assets_dir = os.path.join(base_dir, "src", "assets")
        png_path = os.path.join(assets_dir, "logo-icon.png") # Ícone solicitado
        ico_path = os.path.join(assets_dir, "favicon.ico")

        # Converte PNG para ICO se não existir (Windows precisa de .ico para taskbar)
        if not os.path.exists(ico_path) and os.path.exists(png_path):
            img = Image.open(png_path)
            img.save(ico_path, format='ICO', sizes=[(32, 32), (64, 64), (128, 128), (256, 256)])
        
        # Define o ícone usando .ico para Windows
        if os.path.exists(ico_path):
            root.iconbitmap(ico_path)
        else:
             # Fallback para .png se a conversão falhar
            icon_img = ImageTk.PhotoImage(file=png_path)
            root.iconphoto(False, icon_img)

    except Exception as e:
        print(f"Erro ao carregar ícone da janela: {e}")
    
    # Inicia com a tela de login
    login_view = LoginView(root)
    login_view.pack(fill="both", expand=True)
    
    root.mainloop()

if __name__ == "__main__":
    main() 