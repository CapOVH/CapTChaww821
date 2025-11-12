# captcha - Quick Start Guide

## 🚀 Getting Started in 5 Minutes

### Step 1: Install & Start Server (2 minutes)

Open PowerShell or Command Prompt:

```powershell
# Navigate to the backend folder
cd "c:\Users\user\Desktop\lua\cloud_triggers_backend"

# Install dependencies
pip install -r requirements.txt

# Start the server
python app.py
```

✅ You should see: "Server running on: http://localhost:5000"

### Step 2: Create Your Account (1 minute)

1. Open browser: `http://localhost:5000/register`
2. Enter your CapTcha auth key (the same one you use in the menu)
3. Create a password
4. Click Register

### Step 3: Create a Script (1 minute)

1. Login at: `http://localhost:5000/login`
2. Click "**+ Create New Script**"
3. Fill in:
   - **Name**: `Test Script`
   - **Resource**: `any`
   - **Code**:
     ```lua
     print("Cloud Triggers Works!")
     TriggerEvent('chat:addMessage', {
         args = { "Cloud Triggers", "Successfully executed!" }
     })
     ```
4. Click "**Save Script**"

### Step 4: Use in CapTcha Menu (1 minute)

1. Open FiveM and load your CapTcha menu
2. Navigate to: **Dynamic Triggers** → **Custom Triggers** tab
3. Click "**Load Cloud Triggers**"
4. Click your "**Test Script**" button
5. Watch it execute!

## 📋 What You've Built

✅ Cloud-based script storage  
✅ Web dashboard for script management  
✅ Resource injection capabilities  
✅ Auth key protected access  
✅ Real-time script execution from menu  

## 🎯 Next Steps

- Create more complex scripts
- Use different resource injection targets
- Organize your scripts by category
- Bind scripts to hotkeys in the menu

## 💡 Example Scripts

### Teleport Script
```lua
local ped = PlayerPedId()
SetEntityCoords(ped, 0.0, 0.0, 72.0, false, false, false, true)
print("Teleported to coords!")
```

### Money Script (QB-Core)
```lua
TriggerServerEvent('qb-core:server:addMoney', 'cash', 10000, 'Cloud Triggers')
```

### Item Spawn (ESX)
```lua
TriggerServerEvent('esx:giveInventoryItem', 'item_standard', 'bread', 10)
```

## 🆘 Having Issues?

### Server won't start
- Make sure Python is installed: `python --version`
- Install Flask: `pip install Flask`

### Can't register
- Check your auth key is valid
- Make sure the CapTcha auth server is reachable

### Scripts not loading in menu
- Confirm backend server is running
- Check you're using the same auth key
- Look for errors in F8 console

## 🔧 Tips & Tricks

1. **Keep the server running** while using the menu
2. **Use the dashboard** to edit scripts on the fly
3. **Test scripts** thoroughly before using on live servers
4. **Backup your database** (`keys.db`) regularly

---

**Enjoy your Cloud Triggers system! 🎉**

Need help? Check the full README.md for detailed documentation.
