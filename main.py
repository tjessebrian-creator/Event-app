import json
import os
from datetime import datetime

from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput


class EventApp(App):
    title = "Event Registration"

    # ---------- storage ----------
    def data_path(self):
        return os.path.join(self.user_data_dir, "event_data.json")

    def load_data(self):
        try:
            with open(self.data_path(), "r") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            return {"event_name": "My Event", "participants": {}}

    def save_data(self):
        with open(self.data_path(), "w") as f:
            json.dump(self.data, f, indent=4)

    # ---------- UI ----------
    def build(self):
        Window.softinput_mode = "below_target"
        self.data = self.load_data()

        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(6))

        self.event_input = TextInput(
            text=self.data["event_name"], hint_text="Event name",
            multiline=False, size_hint_y=None, height=dp(44))
        self.event_input.bind(on_text_validate=self.save_event_name)
        root.add_widget(self.event_input)

        self.name_input = TextInput(
            hint_text="Full name", multiline=False,
            size_hint_y=None, height=dp(44))
        self.email_input = TextInput(
            hint_text="Email", multiline=False,
            size_hint_y=None, height=dp(44))
        self.id_input = TextInput(
            hint_text="Participant ID (P001) or search text", multiline=False,
            size_hint_y=None, height=dp(44))
        for w in (self.name_input, self.email_input, self.id_input):
            root.add_widget(w)

        grid = GridLayout(cols=2, spacing=dp(6), size_hint_y=None,
                          height=dp(200))
        for text, handler in [
            ("Register", self.register),
            ("Mark Present", self.mark_present),
            ("Mark Absent", self.mark_absent),
            ("Search", self.search),
            ("View All", self.view_all),
            ("Summary", self.summary),
            ("Clear Fields", self.clear_fields),
        ]:
            grid.add_widget(Button(text=text, on_release=handler))
        root.add_widget(grid)

        self.output = Label(text="Welcome! Register a participant.",
                            size_hint_y=None, halign="left", valign="top",
                            markup=False)
        self.output.bind(
            width=lambda *a: setattr(
                self.output, "text_size", (self.output.width, None)),
            texture_size=lambda *a: setattr(
                self.output, "height", self.output.texture_size[1]))
        scroll = ScrollView()
        scroll.add_widget(self.output)
        root.add_widget(scroll)

        return root

    # ---------- helpers ----------
    def show(self, message):
        self.output.text = message

    def save_event_name(self, *args):
        self.data["event_name"] = self.event_input.text.strip() or "My Event"
        self.save_data()

    def clear_fields(self, *args):
        self.name_input.text = ""
        self.email_input.text = ""
        self.id_input.text = ""

    def is_duplicate(self, name, email):
        for p in self.data["participants"].values():
            if p["email"].lower() == email.lower():
                return True
            if p["name"].lower() == name.lower():
                return True
        return False

    # ---------- actions ----------
    def register(self, *args):
        self.save_event_name()
        name = self.name_input.text.strip()
        email = self.email_input.text.strip()

        if not name or not email:
            return self.show("Name and email are required.")
        if "@" not in email or "." not in email:
            return self.show("Please enter a valid email.")
        if self.is_duplicate(name, email):
            return self.show(
                "This participant is already registered.\n"
                "Duplicate not allowed.")

        pid = f"P{len(self.data['participants']) + 1:03d}"
        self.data["participants"][pid] = {
            "name": name,
            "email": email,
            "registered_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "attended": False,
            "attended_at": None,
        }
        self.save_data()
        self.clear_fields()
        self.show(f"Registered!\nParticipant ID: {pid}")

    def mark_present(self, *args):
        pid = self.id_input.text.strip().upper()
        p = self.data["participants"].get(pid)

        if p is None:
            return self.show("Participant ID not found.")
        if p["attended"]:
            return self.show(
                f"{p['name']} is already marked present\n({p['attended_at']}).")

        p["attended"] = True
        p["attended_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.save_data()
        self.show(f"{p['name']} marked as present.")

    def mark_absent(self, *args):
        pid = self.id_input.text.strip().upper()
        p = self.data["participants"].get(pid)

        if p is None:
            return self.show("Participant ID not found.")
        if not p["attended"]:
            return self.show(f"{p['name']} is already marked absent.")

        p["attended"] = False
        p["attended_at"] = None
        self.save_data()
        self.show(f"{p['name']} marked as absent.")

    def search(self, *args):
        key = self.id_input.text.strip().lower()
        if not key:
            return self.show("Type a name, email, or ID in the last box.")
        lines = []
        for pid, p in self.data["participants"].items():
            if (key in p["name"].lower() or key in p["email"].lower()
                    or key == pid.lower()):
                status = "Present" if p["attended"] else "Absent"
                lines.append(f"{pid} | {p['name']}\n    {p['email']} | {status}")
        self.show("\n".join(lines) if lines else "No match found.")

    def view_all(self, *args):
        if not self.data["participants"]:
            return self.show("No participants yet.")
        lines = []
        for pid, p in self.data["participants"].items():
            status = "Present" if p["attended"] else "Absent"
            lines.append(f"{pid} | {p['name']}\n    {p['email']} | {status}")
        self.show("\n".join(lines))

    def summary(self, *args):
        total = len(self.data["participants"])
        present = sum(1 for p in self.data["participants"].values()
                      if p["attended"])
        rate = (present / total * 100) if total else 0
        self.show(
            f"Summary: {self.data['event_name']}\n"
            f"Registered : {total}\n"
            f"Present    : {present}\n"
            f"Absent     : {total - present}\n"
            f"Attendance : {rate:.1f}%")


if __name__ == "__main__":
    EventApp().run() 
