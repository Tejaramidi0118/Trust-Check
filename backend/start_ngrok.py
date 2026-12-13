from pyngrok import ngrok
import time

def start_tunnel():
    try:
        # Open a HTTP tunnel on port 8000
        public_url = ngrok.connect(8000).public_url
        print("**************************************************")
        print(f"NGROK PUBLIC URL: {public_url}")
        print(f"WHATSAPP ENDPOINT: {public_url}/bot/whatsapp")
        print("**************************************************")
        
        # Keep the script running
        while True:
            time.sleep(1)
            
    except Exception as e:
        print(f"Error starting ngrok: {e}")
        if "ERR_NGROK_4018" in str(e) or "authentication" in str(e).lower():
            print("\nIMPORTANT: You are missing your Ngrok Authtoken.")
            print("1. Go to https://dashboard.ngrok.com/get-started/your-authtoken")
            print("2. Run this command in your terminal:")
            print("   ngrok config add-authtoken YOUR_TOKEN")
            print("   (Or if using pyngrok: ngrok.set_auth_token('YOUR_TOKEN') inside the script)")

if __name__ == "__main__":
    start_tunnel()
