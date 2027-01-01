import webview
from src.controllers.main_controller import MainController
import os  # <-- Importe o os

if __name__ == '__main__':
    controller = MainController()
    
    window = webview.create_window(
        title='',
        url='web/index.html',
        js_api=controller,  # <--- Apenas uma API
        width=1100,
        height=800,
        frameless=True,
        easy_drag=False
    )
    
    webview.start(debug=False)