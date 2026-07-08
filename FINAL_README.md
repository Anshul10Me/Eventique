# Eventique 🎟️ - Comprehensive Setup Guide

Welcome to Eventique! This guide will walk you through the entire process of setting up and running the project on your local machine. Follow these steps carefully, and you'll have the app running in no time.

## 📋 Prerequisites
Before you begin, ensure you have the following installed on your system:
- **Python 3.8+**: Download and install from [python.org](https://www.python.org/downloads/). *(Make sure to check "Add Python to PATH" during installation if on Windows).*
- **Git**: (Optional, but recommended) Download from [git-scm.com](https://git-scm.com/downloads)
- A Code Editor like **Visual Studio Code (VS Code)**.

---

## 🛠️ Step 1: Get the Project
1. Open your terminal or command prompt.
2. Navigate to the folder where you want to keep the project.
3. Clone the repository (or extract the provided ZIP file into a folder named `eventique`).
   ```bash
   cd your-workspace
   # If using Git: git clone <repo_url> eventique
   cd eventique
   ```

---

## 🐍 Step 2: Create a Virtual Environment
A virtual environment keeps the project's Python packages separate from your global Python setup, preventing version conflicts.
1. Run the following command to create a virtual environment named `venv`:
   ```bash
   python -m venv venv
   ```
2. **Activate the virtual environment**:
   - **Windows**:
     ```bash
     venv\Scripts\activate
     ```
   - **macOS / Linux**:
     ```bash
     source venv/bin/activate
     ```
   *(You should see `(venv)` appear at the beginning of your terminal line, indicating it is active).*

---

## 📦 Step 3: Install Dependencies
With the virtual environment activated, install the required Python packages:
```bash
pip install -r requirements.txt
```

---

## 🗄️ Step 4: Configure MongoDB Atlas (Database)
Eventique uses MongoDB to store events, users, and bookings in the cloud.
1. Go to MongoDB Atlas and create a free account or log in.
2. Click **Build a Database** and select the **FREE M0** cluster option.
3. Choose your cloud provider and region, then click **Create**.
4. **Set up Database Access** (Username and Password):
   - Choose a username and a secure password. **Save these, you will need them!**
   - Click **Create User**.
5. **Set up Network Access**:
   - Under "IP Access List", select **My Local Environment** or click **Add IP Address**.
   - To make development easier, choose **Allow Access from Anywhere** (`0.0.0.0/0`).
   - Click **Finish and Close**.
6. **Get your Connection String**:
   - Go back to your Database cluster overview and click **Connect**.
   - Select **Drivers** (Python).
   - Copy the connection string provided (it looks something like `mongodb+srv://<username>:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority`).

---

## 💳 Step 5: Configure Razorpay (Payments)
To enable the booking and payment features, set up a test Razorpay account.
1. Go to Razorpay and sign up for a free account.
2. Log in to the Razorpay Dashboard.
3. Ensure you are in **Test Mode** (there is usually a toggle at the top or side menu).
4. Go to **Settings** -> **API Keys** -> click **Generate Test Key**.
5. Copy the **Key Id** and **Key Secret**.

---

## 🔐 Step 6: Create the Configuration File
You need to provide the app with the database and payment credentials.
1. In the root `eventique` folder, create a new file named exactly `.env`.
2. Open the `.env` file in your code editor and paste the following content:

   ```ini
   # Flask Secret Key for sessions/JWT (You can put any random string here)
   SECRET_KEY="your_super_secret_flask_key_here"

   # MongoDB Connection String
   # Replace <username> and <password> with your actual MongoDB user credentials from Step 4!
   MONGO_URI="mongodb+srv://<username>:<password>@cluster0.xxxxx.mongodb.net/?appName=Cluster0"

   # Razorpay Credentials (from Step 5)
   RAZORPAY_KEY_ID="rzp_test_XXXXXXXXXXXX"
   RAZORPAY_KEY_SECRET="your_razorpay_secret_here"
   ```

*(Note: Never share your `.env` file or commit it to GitHub. It contains your private keys!)*

---

## 🚀 Step 7: Run the Application
1. Ensure your terminal is still inside the `eventique` folder and the `(venv)` is active.
2. Start the Flask server:
   ```bash
   python app.py
   ```
3. Open your web browser and navigate to: **http://localhost:5000**

---

## 🎭 Step 8: Exploring the App & Creating an Admin
1. **Seed Data**: The application is configured to automatically add demo events to your database the first time you run `python app.py`. You should see them right on the home page!
2. **Create an Admin User**:
   - On the website, click **Sign Up** and create a standard user account.
   - Go back to your **MongoDB Atlas dashboard**, open your cluster, and click **Browse Collections**.
   - Expand the `eventique` database and click the `users` collection.
   - Find the document for the user you just created. Hover over the `"role": "user"` field, click the edit (pencil) icon, and change it to `"admin"`. Click **Update**.
   - Refresh or log back into the app. You will now see an **Admin Dashboard** button in the navigation bar, allowing you to create, edit, and delete events!

🎉 **Congratulations! You have successfully set up and run Eventique.**