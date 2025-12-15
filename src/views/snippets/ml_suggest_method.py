
    def suggest_category_ml(self, event=None):
        description = self.desc_entry.get()
        if len(description) < 3: return
        
        suggestion = self.ml_controller.suggest_category(description)
        predicted_cat = suggestion.get('category')
        confidence = suggestion.get('confidence', 0)
        
        if predicted_cat and confidence > 0.4:
            # Verifica se categoria existe na lista atual
            current_values = self.categoria_combo.cget("values")
            # Se a categoria prevista estiver na lista, seleciona
            if predicted_cat in current_values and predicted_cat != self.categoria_var.get():
                self.categoria_var.set(predicted_cat)
                
                # Feedback visual
                original_bg = self.desc_entry.cget("fg_color")
                self.desc_entry.configure(fg_color="#311b92") # Roxo ML
                self.after(500, lambda: self.desc_entry.configure(fg_color=original_bg))
