# captcha

A cloud-based custom script management system for your CapTcha Menu that allows you to create, store, and execute Lua scripts with resource injection capabilities.

## Features

- 🔐 **Secure Authentication**: Uses your existing CapTcha auth key validation system
- ☁️ **Cloud Storage**: Store your custom scripts in the cloud
- 🎯 **Resource Injection**: Execute scripts in specific FiveM resources
- 📝 **Code Editor**: Built-in Lua code editor with syntax highlighting
- 🚀 **Easy Execution**: Load and run your scripts directly from the CapTcha menu

## Installation & Setup

### 1. Install Python Dependencies

```bash
cd c:\Users\user\Desktop\lua\cloud_triggers_backend
pip install -r requirements.txt
```

### 2. Start the Backend Server

```bash
python app.py
```

The server will start on `http://localhost:5000`

You should see:
```
============================================================
Cloud Triggers Backend Server
============================================================
Server running on: http://localhost:5000
Register at: http://localhost:5000/register
Login at: http://localhost:5000/login
============================================================
```

### 3. Register Your Account

1. Open your browser and go to: `http://localhost:5000/register`
2. Enter your **CapTcha auth key** (same one used in your menu)
3. Choose a password
4. Click **Register**

> **Note**: Your auth key will be validated against the CapTcha authentication server. Only valid keys can register.

### 4. Create Your First Script

1. Login at `http://localhost:5000/login` with your auth key and password
2. Click **"+ Create New Script"**
3. Fill in the form:
   - **Script Name**: A descriptive name for your script
   - **Resource to Inject**: Choose which resource to inject into (e.g., `es_extended`, `qb-core`, or `any`)
   - **Lua Code**: Write your Lua code in the editor
4. Click **"Save Script"**

### Example Script

Here's a simple example script:

```lua
-- Print a message
print("Hello from Cloud Triggers!")

-- Trigger a server event
TriggerServerEvent('some:event', 'data')

-- Get player position
local ped = PlayerPedId()
local coords = GetEntityCoords(ped)
print("Player position:", coords.x, coords.y, coords.z)
```

## Using Cloud Triggers in CapTcha Menu

1. **Load your CapTcha menu** in FiveM
2. Navigate to **Dynamic Triggers → Custom Triggers** tab
3. Click **"Load Cloud Triggers"**
4. Your scripts will be loaded and displayed as buttons
5. Click any script button to execute it

## How It Works

### Security & Encryption

- Your scripts are stored on the backend server
- Scripts are Base64 encoded during transmission for safety
- Auth key validation ensures only authorized users can access their scripts
- Scripts are executed using `MachoInjectResource` API with the selected resource

### Resource Injection

When you create a script, you can choose which resource to inject it into:

- **any**: Injects into any available legitimate resource
- **es_extended**: Injects into ESX framework
- **qb-core**: Injects into QB-Core framework
- **ox_lib**: Injects into ox_lib
- **oxmysql**: Injects into oxmysql
- **monitor**: Injects into monitor resource

This allows your scripts to bypass event tokenization and access resource-specific functions.

## API Endpoints

### For Web Dashboard

- `GET /` - Home page
- `GET /register` - Registration page
- `POST /register` - Register new user
- `GET /login` - Login page
- `POST /login` - User login
- `GET /dashboard` - User dashboard
- `GET /api/scripts/list` - Get user's scripts
- `POST /api/scripts/create` - Create new script
- `GET /api/scripts/<id>` - Get specific script
- `PUT /api/scripts/<id>` - Update script
- `DELETE /api/scripts/<id>` - Delete script

### For Lua Menu

- `GET /api/scripts?auth_key=<key>` - Fetch all scripts for a user (used by the menu)

## File Structure

```
cloud_triggers_backend/
├── app.py                  # Flask backend server
├── requirements.txt        # Python dependencies
├── cloud_triggers.db       # SQLite database (auto-created)
├── templates/
│   ├── index.html         # Home page
│   ├── register.html      # Registration page
│   ├── login.html         # Login page
│   └── dashboard.html     # Script management dashboard
└── README.md              # This file
```

## Database Schema

### Users Table
- `id`: Primary key
- `auth_key`: CapTcha authentication key (unique)
- `password_hash`: SHA256 hashed password
- `discord_name`: Discord username from auth system
- `user_id`: Discord user ID from auth system
- `created_at`: Account creation timestamp

### Scripts Table
- `id`: Primary key
- `user_auth_key`: Foreign key to users
- `script_name`: Name of the script
- `script_code`: Lua code content
- `resource_name`: Resource to inject into
- `created_at`: Script creation timestamp
- `updated_at`: Last update timestamp

## Troubleshooting

### "Failed to connect to Cloud Triggers server"

- Make sure the Python backend is running (`python app.py`)
- Check that the server is running on `http://localhost:5000`
- Verify your firewall isn't blocking the connection

### "Invalid or expired auth key"

- Your auth key must be valid in the CapTcha system
- Check your key at: `http://194.24.161.145/ricomodz/raw?key=YOUR_KEY`
- Make sure your key hasn't expired

### "No cloud triggers found"

- You need to create scripts first at `http://localhost:5000/dashboard`
- Make sure you're logged in with the same auth key used in the menu

## Advanced Usage

### Deploying to a Server

To make this accessible from anywhere (not just localhost):

1. Change `app.run(host='0.0.0.0', port=5000)` in `app.py`
2. Update the URL in the Lua menu from `http://localhost:5000` to your server IP
3. Consider using a proper web server like nginx with gunicorn for production
4. Add SSL/HTTPS for security

### Custom Backend URL

If you deploy the backend to a different server, update line 9863 in `CapTcha menu.lua`:

```lua
local response = MachoWebRequest("http://YOUR_SERVER_IP:5000/api/scripts?auth_key=" .. authKey)
```

And also update line 9895 to show the correct dashboard URL.

## Credits

- **CapTcha Menu System**: Integration with Macho API
- **Backend**: Flask + SQLite
- **Frontend**: HTML/CSS/JavaScript with CodeMirror for syntax highlighting

---

**Note**: This system is designed to work with the Nexus Menu and requires a valid Nexus auth key. Keep your credentials secure and never share your auth key or password with anyone.
