import customtkinter as ctk

app = ctk.CTk()
frame = ctk.CTkScrollableFrame(app)
frame.pack(fill="both", expand=True)

btn = ctk.CTkButton(frame, text="Test")
btn.pack()

print("Children before:", frame.winfo_children())

# Destroy children
for w in frame.winfo_children():
    w.destroy()

print("Children after:", frame.winfo_children())

app.after(500, app.quit)
app.mainloop()
