
    def login_google(self):
        result = self.auth_controller.sign_in_with_google()
        
        if result['success']:
            self.show_main_view(result['user'])
        else:
            self.show_error(result.get('error', "Erro no login com Google"))
