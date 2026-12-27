import os
import random
import shutil
from datetime import datetime

# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────
class Config:
    USERS_FILE      = "users.txt"
    ADMINS_FILE     = "admins.txt"
    COMPLAINTS_FILE = "complaints.txt"
    TRACKING_FILE   = "complaint_tracking.txt"
    FEEDBACK_FILE   = "feedback.txt"
    IMAGES_DIR      = "images"
    SEP             = "|"
    COMPLAINT_FIELDS = ["id", "username", "location", "category", "description", "image", "date", "time", "status"]

# ─────────────────────────────────────────────
# DATA MODELS
# ─────────────────────────────────────────────
class Record:
    def display(self):
        print('Record Details')

class Person:
    def __init__(self, name):
        self.name = name

class Complaint(Record):
    """Represents a single civic issue complaint."""
    
    def __init__(self, id, username, location, category, description, image, date, time, status="Pending"):
        self.__id = id
        self.username = username
        self.location = location
        self.category = category
        self.description = description
        self.image = image
        self.date = date
        self.time = time
        self.status = status

    @property
    def id(self):
        return self.__id

    def update_status(self, status):
        self.status = status

    def display(self):
        print(f'Complaint ID : {self.id}')
        print(f'Category     : {self.category}')
        print(f'Status       : {self.status}')

    def to_delimited_string(self):
        """Converts the object properties to a file-safe string."""
        data = [
            self.id, self.username, self.location, self.category, 
            self.description, self.image, self.date, self.time, self.status
        ]
        return Config.SEP.join(data)

    @classmethod
    def from_delimited_string(cls, line):
        """Creates a Complaint object from a line in the text file."""
        parts = line.strip().split(Config.SEP)
        if len(parts) == len(Config.COMPLAINT_FIELDS):
            return cls(*parts)
        return None

class Feedback(Record):
    """Represents user feedback for a resolved complaint."""
    def __init__(self, complaint_id, rating, comments):
        self.complaint_id = complaint_id
        self.rating = rating
        self.comments = comments

    def display(self):
        print(f'Complaint ID : {self.complaint_id}')
        print(f'Rating       : {self.rating}')
        print(f'Comments     : {self.comments}')

# ─────────────────────────────────────────────
# MANAGERS (BEHAVIOR & LOGIC)
# ─────────────────────────────────────────────
class FileManager:
    """Handles basic system initialization and file setup."""
    
    @staticmethod
    def initialize_system():
        os.makedirs(Config.IMAGES_DIR, exist_ok=True)
        files = [
            Config.USERS_FILE, Config.ADMINS_FILE, Config.COMPLAINTS_FILE, 
            Config.TRACKING_FILE, Config.FEEDBACK_FILE
        ]
        for f in files:
            if not os.path.exists(f):
                open(f, "w").close()

class Citizen(Person):
    pass

class Admin(Person):
    pass

class BaseManager:
    def read_lines(self, filename):
        with open(filename) as f:
            return f.readlines()

    def append_line(self, filename, data):
        with open(filename, 'a') as f:
            f.write(data + '\n')

class AuthManager:
    """Handles user and admin authentication."""
    
    @staticmethod
    def verify_user(username, aadhaar):
        with open(Config.USERS_FILE) as f:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) == 2 and parts[0] == username and parts[1] == aadhaar:
                    return True
        return False

    @staticmethod
    def verify_admin(admin_id, password):
        with open(Config.ADMINS_FILE) as f:
            for line in f:
                parts = line.strip().split(",")
                if len(parts) == 2 and parts[0] == admin_id and parts[1] == password:
                    return True
        return False

class ComplaintManager(BaseManager):
    """Handles all operations related to complaints."""
    
    def get_all_complaints(self):
        complaints = []
        with open(Config.COMPLAINTS_FILE) as f:
            for line in f:
                if line.strip():
                    complaint = Complaint.from_delimited_string(line)
                    if complaint:
                        complaints.append(complaint)
        return complaints

    def save_complaint(self, complaint):
        with open(Config.COMPLAINTS_FILE, "a") as f:
            f.write(complaint.to_delimited_string() + "\n")

    def update_status(self, complaint_id, new_status, admin_id):
        complaints = self.get_all_complaints()
        
        # Overwrite file with updated list
        with open(Config.COMPLAINTS_FILE, "w") as f:
            for c in complaints:
                if c.id == complaint_id:
                    c.update_status(new_status)
                f.write(c.to_delimited_string() + "\n")
        
        # Log the change
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(Config.TRACKING_FILE, "a") as f:
            f.write(f"{complaint_id}{Config.SEP}{new_status}{Config.SEP}{admin_id}{Config.SEP}{now}\n")

    def generate_id(self):
        existing_ids = {c.id for c in self.get_all_complaints()}
        while True:
            cid = f"CMP{random.randint(100000, 999999)}"
            if cid not in existing_ids:
                return cid

    def get_tracking_history(self, complaint_id):
        history = []
        with open(Config.TRACKING_FILE) as f:
            for line in f:
                parts = line.strip().split(Config.SEP)
                if len(parts) == 4 and parts[0] == complaint_id:
                    history.append({
                        "status": parts[1],
                        "admin": parts[2],
                        "datetime": parts[3]
                    })
        return history

class FeedbackManager(BaseManager):
    """Handles all operations related to feedback."""
    
    def get_all_feedback(self):
        records = []
        with open(Config.FEEDBACK_FILE) as f:
            for line in f:
                parts = line.strip().split(Config.SEP)
                if len(parts) >= 3:
                    records.append(Feedback(parts[0], parts[1], " ".join(parts[2:])))
        return records

    def save_feedback(self, feedback_obj):
        with open(Config.FEEDBACK_FILE, "a") as f:
            f.write(f"{feedback_obj.complaint_id}{Config.SEP}{feedback_obj.rating}{Config.SEP}{feedback_obj.comments}\n")

# ─────────────────────────────────────────────
# APPLICATION CONTROLLER / UI
# ─────────────────────────────────────────────
class CivicApp:
    """The main application controller handling UI and interactions."""
    
    def __init__(self):
        FileManager.initialize_system()
        self.auth_manager = AuthManager()
        self.complaint_manager = ComplaintManager()
        self.feedback_manager = FeedbackManager()

    def print_line(self):
        print("-" * 50)

    def print_header(self, title):
        print("\n" + "=" * 50)
        print(f"  {title}")
        print("=" * 50)

    # --- MAIN MENU ---
    def run(self):
        while True:
            self.print_header("Civic Issue Reporting System")
            print("  1. Login as Citizen (User)")
            print("  2. Login as Admin")
            print("  3. Exit")
            self.print_line()
            choice = input("Select role: ").strip()

            if   choice == "1": self.user_login()
            elif choice == "2": self.admin_login()
            elif choice == "3":
                print("\nThank you. Goodbye!\n")
                break
            else:
                print("[!] Invalid option. Try again.")

    # --- USER MODULE ---
    def user_login(self):
        self.print_header("User Login")
        username = input("Enter Username      : ").strip()
        aadhaar  = input("Enter Aadhaar Number: ").strip()

        if not aadhaar.isdigit() or len(aadhaar) != 12:
            print("\n[ERROR] Aadhaar must be exactly 12 digits.")
            return

        if self.auth_manager.verify_user(username, aadhaar):
            print(f"\n[SUCCESS] Welcome, {username}!")
            self.user_dashboard(username)
        else:
            print("\n[ACCESS DENIED] Invalid username or Aadhaar number.")

    def user_dashboard(self, username):
        while True:
            self.print_header(f"User Dashboard — {username}")
            print("  1. Report a Problem")
            print("  2. Track My Complaints")
            print("  3. Submit Feedback")
            print("  4. Logout")
            self.print_line()
            choice = input("Select option: ").strip()

            if   choice == "1": self.report_problem(username)
            elif choice == "2": self.track_complaints(username)
            elif choice == "3": self.submit_feedback(username)
            elif choice == "4":
                print("\nLogged out successfully.")
                break
            else:
                print("[!] Invalid option. Try again.")

    def report_problem(self, username):
        self.print_header("Report a Problem")

        location = input("Enter Location / Area : ").strip()
        if not location:
            print("[ERROR] Location cannot be empty.")
            return

        print("\nCategories:")
        categories = [
            "Roads & Potholes", "Water Supply", "Electricity",
            "Sanitation & Garbage", "Street Lights", "Public Property",
            "Sewage & Drainage", "Other"
        ]
        for i, cat in enumerate(categories, 1):
            print(f"  {i}. {cat}")

        cat_choice = input("\nSelect category number: ").strip()
        if not cat_choice.isdigit() or not (1 <= int(cat_choice) <= len(categories)):
            print("[ERROR] Invalid category selection.")
            return
        category = categories[int(cat_choice) - 1]

        description = input("Enter Description     : ").strip()
        if not description:
            print("[ERROR] Description cannot be empty.")
            return

        image_name = "None"
        image_input = input("Enter image file path (or press Enter to skip): ").strip()
        if image_input:
            if os.path.isfile(image_input):
                image_name = os.path.basename(image_input)
                shutil.copy2(image_input, os.path.join(Config.IMAGES_DIR, image_name))
                print(f"[INFO] Image saved: {image_name}")
            else:
                print("[WARNING] File not found. Skipping image upload.")

        now = datetime.now()
        complaint = Complaint(
            id=self.complaint_manager.generate_id(),
            username=username,
            location=location.replace(Config.SEP, " "),
            category=category,
            description=description.replace(Config.SEP, " "),
            image=image_name,
            date=now.strftime("%Y-%m-%d"),
            time=now.strftime("%H:%M:%S")
        )

        self.complaint_manager.save_complaint(complaint)
        self.print_line()
        print("[SUCCESS] Complaint submitted!")
        print(f"  Complaint ID : {complaint.id}")
        print(f"  Category     : {complaint.category}")
        print(f"  Status       : {complaint.status}")
        print("  Save your Complaint ID for tracking.")
        self.print_line()

    def track_complaints(self, username):
        self.print_header("Track My Complaints")
        user_complaints = [c for c in self.complaint_manager.get_all_complaints() if c.username == username]

        if not user_complaints:
            print("No complaints found for your account.")
            return

        print(f"{'ID':<12} {'Category':<22} {'Date':<12} {'Status'}")
        self.print_line()
        for c in user_complaints:
            print(f"{c.id:<12} {c.category:<22} {c.date:<12} {c.status}")

        self.print_line()
        cid = input("Enter Complaint ID for full details (or press Enter to skip): ").strip().upper()
        if cid:
            c = next((x for x in user_complaints if x.id == cid), None)
            if c:
                self.print_header(f"Details — {cid}")
                print(f"  Category       : {c.category}")
                print(f"  Location       : {c.location}")
                print(f"  Description    : {c.description}")
                print(f"  Date & Time    : {c.date} {c.time}")
                print(f"  Current Status : {c.status}")
                
                history = self.complaint_manager.get_tracking_history(cid)
                print("\n  Status History:")
                if history:
                    for t in history:
                        print(f"    {t['datetime']}  ->  {t['status']}  (by {t['admin']})")
                else:
                    print("    No updates yet.")
            else:
                print("[ERROR] Complaint ID not found.")

    def submit_feedback(self, username):
        self.print_header("Submit Feedback")

        resolved_ids = [c.id for c in self.complaint_manager.get_all_complaints() 
                        if c.username == username and c.status == "Resolved"]
        already_done = {f.complaint_id for f in self.feedback_manager.get_all_feedback()}
        available = [cid for cid in resolved_ids if cid not in already_done]

        if not available:
            print("No resolved complaints available for feedback right now.")
            return

        print("Resolved complaints eligible for feedback:")
        for cid in available:
            print(f"  - {cid}")

        cid = input("\nEnter Complaint ID: ").strip().upper()
        if cid not in available:
            print("[ERROR] Invalid Complaint ID.")
            return

        rating = input("Enter Rating (1 to 5): ").strip()
        if not rating.isdigit() or not (1 <= int(rating) <= 5):
            print("[ERROR] Rating must be between 1 and 5.")
            return

        comments = input("Enter Comments       : ").strip()
        if not comments:
            print("[ERROR] Comments cannot be empty.")
            return

        new_feedback = Feedback(cid, rating, comments)
        self.feedback_manager.save_feedback(new_feedback)
        print(f"\n[SUCCESS] Feedback submitted! Rating: {'*' * int(rating)} ({rating}/5)")

    # --- ADMIN MODULE ---
    def admin_login(self):
        self.print_header("Admin Login")
        admin_id = input("Enter Admin ID  : ").strip()
        password = input("Enter Password  : ").strip()

        if self.auth_manager.verify_admin(admin_id, password):
            print(f"\n[SUCCESS] Welcome, {admin_id}!")
            self.admin_dashboard(admin_id)
        else:
            print("\n[ACCESS DENIED] Invalid Admin ID or Password.")

    def admin_dashboard(self, admin_id):
        while True:
            complaints = self.complaint_manager.get_all_complaints()
            total    = len(complaints)
            pending  = sum(1 for c in complaints if c.status == "Pending")
            progress = sum(1 for c in complaints if c.status == "In Progress")
            resolved = sum(1 for c in complaints if c.status == "Resolved")

            self.print_header(f"Admin Dashboard — {admin_id}")
            print(f"  Total: {total}  |  Pending: {pending}  |  "
                  f"In Progress: {progress}  |  Resolved: {resolved}")
            self.print_line()
            print("  1. View Today's Complaints")
            print("  2. View All Complaints")
            print("  3. Update Complaint Status")
            print("  4. Analytics Dashboard")
            print("  5. Review Feedback")
            print("  6. Logout")
            self.print_line()
            choice = input("Select option: ").strip()

            if   choice == "1": self.view_complaints(mode="today")
            elif choice == "2": self.view_complaints(mode="all")
            elif choice == "3": self.update_complaint_status_menu(admin_id)
            elif choice == "4": self.analytics_dashboard()
            elif choice == "5": self.review_feedback()
            elif choice == "6":
                print("\nAdmin logged out.")
                break
            else:
                print("[!] Invalid option. Try again.")

    def view_complaints(self, mode="all"):
        title = "Today's Complaints" if mode == "today" else "All Complaints"
        self.print_header(title)

        complaints = self.complaint_manager.get_all_complaints()
        today = datetime.now().strftime("%Y-%m-%d")

        if mode == "today":
            complaints = [c for c in complaints if c.date == today]

        if not complaints:
            print("No complaints found.")
            return

        print(f"{'ID':<12} {'User':<10} {'Category':<22} {'Date':<12} {'Status'}")
        self.print_line()
        for c in complaints:
            print(f"{c.id:<12} {c.username:<10} {c.category:<22} {c.date:<12} {c.status}")

        self.print_line()
        cid = input("Enter Complaint ID for full details (or Enter to go back): ").strip().upper()
        if cid:
            c = next((x for x in complaints if x.id == cid), None)
            if c:
                self.print_header(f"Details — {cid}")
                print(f"  User           : {c.username}")
                print(f"  Location       : {c.location}")
                print(f"  Category       : {c.category}")
                print(f"  Description    : {c.description}")
                print(f"  Date & Time    : {c.date} {c.time}")
                print(f"  Status         : {c.status}")
                if c.image != "None":
                    image_path = os.path.join(Config.IMAGES_DIR, c.image)
                    print(f"\n  Image Path: {os.path.abspath(image_path)}")
            else:
                print("[ERROR] Complaint ID not found.")

    def update_complaint_status_menu(self, admin_id):
        self.print_header("Update Complaint Status")

        complaints = self.complaint_manager.get_all_complaints()
        print(f"{'ID':<12} {'User':<10} {'Category':<22} {'Status'}")
        self.print_line()
        for c in complaints:
            print(f"{c.id:<12} {c.username:<10} {c.category:<22} {c.status}")

        self.print_line()
        cid = input("Enter Complaint ID to update: ").strip().upper()
        c = next((x for x in complaints if x.id == cid), None)

        if not c:
            print("[ERROR] Complaint ID not found.")
            return

        print(f"\nCurrent Status: {c.status}")
        print("  1. Assigned")
        print("  2. In Progress")
        print("  3. Resolved")

        status_map = {"1": "Assigned", "2": "In Progress", "3": "Resolved"}
        choice = input("Select new status: ").strip()

        if choice not in status_map:
            print("[ERROR] Invalid selection.")
            return

        new_status = status_map[choice]
        self.complaint_manager.update_status(cid, new_status, admin_id)
        print(f"\n[SUCCESS] Complaint {cid} updated to '{new_status}'.")

    def analytics_dashboard(self):
        self.print_header("Analytics Dashboard")
        complaints = self.complaint_manager.get_all_complaints()
        if not complaints:
            print("No complaints data available.")
            return

        print("\n[ Status Summary ]")
        self.print_line()
        status_count = {}
        for c in complaints:
            status_count[c.status] = status_count.get(c.status, 0) + 1
        for status, count in sorted(status_count.items()):
            bar = "#" * count
            print(f"  {status:<15}: {bar} ({count})")

        print("\n[ Category-wise Count ]")
        self.print_line()
        cat_count = {}
        for c in complaints:
            cat_count[c.category] = cat_count.get(c.category, 0) + 1
        for cat, count in sorted(cat_count.items(), key=lambda x: x[1], reverse=True):
            print(f"  {cat:<25}: {count}")

        print("\n[ Area-wise Count ]")
        self.print_line()
        area_count = {}
        for c in complaints:
            area_count[c.location] = area_count.get(c.location, 0) + 1
        for area, count in sorted(area_count.items(), key=lambda x: x[1], reverse=True):
            print(f"  {area:<30}: {count}")

        self.print_line()
        print(f"  Total Complaints: {len(complaints)}")
        self.print_line()

    def review_feedback(self):
        self.print_header("User Feedback Review")
        feedbacks = self.feedback_manager.get_all_feedback()
        if not feedbacks:
            print("No feedback submitted yet.")
            return

        ratings = [int(f.rating) for f in feedbacks]
        avg = sum(ratings) / len(ratings)

        print(f"  Total Responses : {len(feedbacks)}")
        print(f"  Average Rating  : {avg:.1f} / 5  ({'*' * round(avg)})")
        self.print_line()
        print(f"{'Complaint ID':<15} {'Rating':<10} Comments")
        self.print_line()
        for f in feedbacks:
            stars = "*" * int(f.rating)
            print(f"  {f.complaint_id:<13} {stars:<10} {f.comments}")
        self.print_line()

# ─────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = CivicApp()
    app.run() 