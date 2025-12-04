import logging
import os
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters, CallbackQueryHandler
from services.downloader import DownloaderService

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Initialize Downloader
downloader = DownloaderService()

# --- Helper Functions ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Welcome to the Universal Downloader Bot! 🎥\n\nSend me a link from YouTube, Instagram, Facebook, Twitter, or TikTok, and I'll download it for you."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Just paste a link! I'll do the rest."
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text
    if not url.startswith("http"):
        await update.message.reply_text("Please send a valid URL.")
        return

    status_msg = await update.message.reply_text("Fetching info... ⏳")

    try:
        # Get info using our existing service
        # Run in executor to avoid blocking the async loop
        loop = asyncio.get_running_loop()
        info = await loop.run_in_executor(None, downloader.get_info, url)
        
        # Store info in user_data context for the callback
        context.user_data['url'] = url
        context.user_data['title'] = info.get('title', 'Unknown Title')

        keyboard = [
            [
                InlineKeyboardButton("Download Video 🎬", callback_data='video'),
                InlineKeyboardButton("Download Audio 🎵", callback_data='audio'),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        thumbnail = info.get('thumbnail')
        caption = f"**{info.get('title')}**\n\nSelect format:"
        
        await status_msg.delete()
        
        if thumbnail:
            await update.message.reply_photo(photo=thumbnail, caption=caption, reply_markup=reply_markup, parse_mode='Markdown')
        else:
            await update.message.reply_text(text=caption, reply_markup=reply_markup, parse_mode='Markdown')

    except Exception as e:
        logging.error(f"Error fetching info: {e}")
        await status_msg.edit_text(f"Error: Could not fetch info. {str(e)}")

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    choice = query.data
    url = context.user_data.get('url')
    
    if not url:
        await query.edit_message_text(text="Session expired. Please send the link again.")
        return

    await query.edit_message_text(text=f"Downloading {choice}... ⬇️")
    
    try:
        loop = asyncio.get_running_loop()
        
        if choice == 'video':
            # Default to best video for bot to keep it simple
            file_path = await loop.run_in_executor(None, downloader.download_video, url, None)
        else:
            file_path = await loop.run_in_executor(None, downloader.download_audio, url)
            
        if not os.path.exists(file_path):
             await query.edit_message_text(text="Download failed. File not found.")
             return

        # Check file size (Telegram limit is 50MB for bots usually, local API server allows 2GB)
        # We assume standard bot API here.
        file_size = os.path.getsize(file_path)
        if file_size > 49 * 1024 * 1024: # 49MB safety margin
             await query.edit_message_text(text="File is too large (>50MB) for me to send directly! 😢")
             # Clean up
             os.remove(file_path)
             return

        await query.edit_message_text(text="Uploading... ⬆️")
        
        chat_id = update.effective_chat.id
        with open(file_path, 'rb') as f:
            if choice == 'video':
                await context.bot.send_video(chat_id=chat_id, video=f, caption=context.user_data.get('title'))
            else:
                await context.bot.send_audio(chat_id=chat_id, audio=f, title=context.user_data.get('title'))
        
        await query.edit_message_text(text="Done! ✅")
        
        # Cleanup
        os.remove(file_path)

    except Exception as e:
        logging.error(f"Error downloading/sending: {e}")
        await query.edit_message_text(text=f"Error occurred: {str(e)}")

if __name__ == '__main__':
    # You need to set the TOKEN env variable
    TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    
    if not TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN environment variable not set.")
        print("Please export it: export TELEGRAM_BOT_TOKEN='your_token_here'")
        exit(1)

    application = ApplicationBuilder().token(TOKEN).build()
    
    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('help', help_command))
    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))
    application.add_handler(CallbackQueryHandler(button_callback))
    
    print("Bot is running...")
    application.run_polling()
