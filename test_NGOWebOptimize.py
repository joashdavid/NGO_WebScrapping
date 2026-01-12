import email
from multiprocessing import context
import os
import time
from datetime import datetime
from dotenv import load_dotenv
load_dotenv() # Moved to top
from PIL import Image
import google.generativeai as genai
from playwright.sync_api import sync_playwright
from pymongo import MongoClient
from db import ngo_collection


# Removed client and MONGO_URI/DB_NAME definitions as they are handled by db.py
# client = MongoClient(os.getenv("MONGO_URI")) # No longer needed here
# MONGO_URI = os.getenv("MONGO_URI")  # No longer needed here
# DB_NAME = os.getenv("MONGO_DB", "ngo_db") # No longer needed here

# Screenshot folder
CAPTCHA_FOLDER = r"C:\Users\Joash B\Documents\PythonWithPlayWright\CaptchaImage"
os.makedirs(CAPTCHA_FOLDER, exist_ok=True)


def take_timestamped_screenshot(element, prefix="CaptchaImageelement"):
    """Take screenshot with timestamped filename and return the path."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(CAPTCHA_FOLDER, f"{prefix}_{timestamp}.png")
    element.screenshot(path=path)
    return path

API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=API_KEY)
def extract_text_from_image(image_path):
    """Extract text from image using Gemini."""
    image = Image.open(image_path)
    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(
        [
            "Extract and return ONLY the text visible in this image.",
            image
        ]
    )
    return response.text.strip()

def solve_and_submit_captcha(page, max_retries=5):
    captcha_error = page.locator(
        "//p[contains(normalize-space(.), 'Invalid captcha')]"
    )
    for attempt in range(1, max_retries + 1):
        print(f"🔁 Captcha attempt {attempt}")
        captcha_element = page.locator("//div[@class='captcha-text']")
        captcha_element.wait_for(state="visible")
        screenshot_path = take_timestamped_screenshot(captcha_element)
        CaptchaText = extract_text_from_image(screenshot_path)
        # Clear & fill captcha
        print(f"Captcha Text: {CaptchaText}")
        page.fill('//input[@id="captchaInput"]', "")
        page.fill('//input[@id="captchaInput"]', CaptchaText)
        time.sleep(1)
        page.click('//p-button[@label="Search"]/button')
        # Wait briefly for toast or results
        time.sleep(0.5)
        try:
            captcha_error.wait_for(state="visible", timeout=2000)
            print("Invalid captcha detected, retrying...")
            continue
        except:
            print("✅ Captcha accepted")
            return True
    raise Exception("Failed captcha after multiple attempts")

def get_dropdown_options(page, dropdown_xpath):
    """Return list of text from a dropdown element."""
    page.click(dropdown_xpath)
    page.wait_for_selector("//div[contains(@class, 'p-dropdown-panel')]//li[@role='option']", state='visible')
    options_locator = page.locator("//div[contains(@class, 'p-dropdown-panel')]//li[@role='option']")
    return [options_locator.nth(i).inner_text().strip() for i in range(options_locator.count())]

def select_all_from_multiselect(page, multiselect_xpath):
    """Opens a multi-select dropdown, clicks the 'Select All' checkbox, and closes it."""
    print(f"  Selecting all from multi-select: {multiselect_xpath}")
    page.click(multiselect_xpath)
    panel_selector = "//div[contains(@class, 'p-multiselect-panel')]"
    page.wait_for_selector(panel_selector, state='visible')
    
    select_all_checkbox_selector = f"{panel_selector}//div[contains(@class, 'p-multiselect-header')]/div[@role='checkbox']"
    page.wait_for_selector(select_all_checkbox_selector, state='visible')
    page.click(select_all_checkbox_selector)
    
    close_button_selector = f"{panel_selector}//button[contains(@class, 'p-multiselect-close')]"
    page.wait_for_selector(close_button_selector, state='visible')
    page.click(close_button_selector)
    print("  Selection complete.")


def scrape_ngo_details(page):
    """Scrapes all details for a single NGO from its details page."""
    print(" scraping NGO details...")
    
    # Helper to safely extract text
    def get_text(locator_str):
        try:
            return page.locator(locator_str).inner_text().strip()
        except Exception:
            return ""

    NGOname = get_text("(//span[@class='title'])[1]").replace("Name", "").strip()
    darpan_id = get_text("(//span[normalize-space()='DARPAN ID']/..)[1]").replace("DARPAN ID", "").strip()
    DARPAN_Registration_Date = get_text("(//span[normalize-space()='DARPAN Registration Date']/..)[1]").replace("DARPAN Registration Date", "").strip()
    NPO_Contact_Mobile_No = get_text("(//span[normalize-space()='NPO Contact Mobile No.']/..)[1]").replace("NPO Contact Mobile No.", "").strip()

    office_bearers = []
    rows = page.locator("((//th[text()='Name'])[1]/../../tr)[position() > 1]")
    for i in range(rows.count()):
        name = get_text(f"((//th[text()='Name'])[1]/../../tr)[position() > 1][{i+1}]/td[1]")
        designation = get_text(f"((//th[text()='Name'])[1]/../../tr)[position() > 1][{i+1}]/td[2]")
        office_bearers.append({"name": name, "designation": designation, "phone": NPO_Contact_Mobile_No})

    Registered_With = get_text("(//span[normalize-space()='Registered With']/..)[1]").replace("Registered With", "").strip()
    Type_of_NPO = get_text("(//span[normalize-space()='Type of NPO']/..)[1]").replace("Type of NPO", "").strip()
    Registration_No = get_text("(//span[normalize-space()='Registration No']/..)[1]").replace("Registration No", "").strip()
    Act_name = get_text("(//span[normalize-space()='Act name']/..)[1]").replace("Act name", "").strip()
    City_of_Registration = get_text("(//span[normalize-space()='City of Registration']/..)[1]").replace("City of Registration", "").strip()
    State_of_Registration = get_text("(//span[normalize-space()='State of Registration']/..)[1]").replace("State of Registration", "").strip()
    Date_of_Registration = get_text("(//span[normalize-space()='Date of Registration (Society / Trust / Entity)']/..)[1]").replace("Date of Registration (Society / Trust / Entity)", "").strip()
    
    Address = get_text("(//span[normalize-space()='Address']/..)[1]").replace("Address", "").strip()
    
    # Click to reveal email if it's hidden
    try:
        page.click("(//span[normalize-space()='NPO Contact Email']/..)[1]/a", timeout=1000)
    except Exception:
        pass # Ignore if not clickable
    NPO_Contact_Email_raw = get_text("(//span[normalize-space()='NPO Contact Email']/..)[1]").replace("NPO Contact Email", "").strip()
    email = NPO_Contact_Email_raw.replace("[at]", "@").replace("[dot]", ".")

    Website_Url = get_text("(//span[normalize-space()='Website Url']/..)[1]").replace("Website Url", "").strip()
    Primary_Sectors = get_text("(//span[normalize-space()='Primary Sectors']/..)[1]").replace("Primary Sectors", "").strip()
    Secondary_Sectors = get_text("(//span[normalize-space()='Secondary Sectors']/..)[1]").replace("Secondary Sectors", "").strip()
    Operational_Area_States = get_text("(//span[normalize-space()='Operational Area - District']/..)[1]").replace("Operational Area - District", "").strip()

    ngo_record = {
        "Darpan_ID": darpan_id, "Name": NGOname, "DARPAN_Registration_Date": DARPAN_Registration_Date,
        "Office_Bearers": office_bearers, "Registered_With": Registered_With, "Type_of_NPO": Type_of_NPO,
        "Registration_No": Registration_No, "Act_name": Act_name, "City_of_Registration": City_of_Registration,
        "State_of_Registration": State_of_Registration, "Date_of_Registration": Date_of_Registration,
        "Address": Address, "NPO_Contact_Email": email, "NPO_Contact_Mobile_No": NPO_Contact_Mobile_No,
        "Website_Url": Website_Url, "Primary_Sectors": Primary_Sectors, "Secondary_Sectors": Secondary_Sectors,
        "Operational_Area_States": Operational_Area_States, "scraped_at": datetime.now()
    }
    
    print(f"✅ Scraped data for {NGOname} ({darpan_id})")
    return ngo_record

def run_playwright():
    with sync_playwright() as p:
        start_time = time.time()
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto('https://ngodarpan.gov.in/#/search-ngo')
        page.wait_for_load_state('load')

        state_dropdown_xpath = '//p-dropdown[@optionlabel="stateName"]/div/div[@role="button"]'
        district_dropdown_xpath = '//p-dropdown[@optionlabel="districtName"]/div/div[@role="button"]'
        sectors_multiselect_xpath = '//p-multiselect[@inputid="sectors"]'
        ngo_types_multiselect_xpath = '//p-multiselect[@inputid="ngoTypes"]'

        state_names = get_dropdown_options(page, state_dropdown_xpath)
        print(f"Found {len(state_names)} states.")

        for state_name in state_names:
            if not state_name or state_name == "Select State": continue
            print(f"\nProcessing State: {state_name}")
            page.click(state_dropdown_xpath)
            state_option_xpath = f"//li[@role='option' and @aria-label='{state_name}']"
            page.wait_for_selector(state_option_xpath, state='visible')
            page.locator(state_option_xpath).click()
            time.sleep(1) # Wait for districts to load

            district_names = get_dropdown_options(page, district_dropdown_xpath)
            print(f"Found {len(district_names)} districts in {state_name}.")

            for district_name in district_names:
                if not district_name or district_name == "Select District": continue
                print(f"  Processing District: {district_name}")
                page.click(district_dropdown_xpath)
                district_option_xpath = f"//li[@role='option' and @aria-label='{district_name}']"
                page.wait_for_selector(district_option_xpath, state='visible')
                page.locator(district_option_xpath).click()
                time.sleep(0.5)

                # Select all sectors and NPO types
                select_all_from_multiselect(page, sectors_multiselect_xpath)
                time.sleep(0.5)
                select_all_from_multiselect(page, ngo_types_multiselect_xpath)
                time.sleep(0.5)

                try:
                    if not solve_and_submit_captcha(page):
                        print("❌ Failed to solve CAPTCHA. Skipping district.")
                        continue
                except Exception as e:
                    print(f"  An error occurred with CAPTCHA: {e}. Skipping district.")
                    page.reload() # Reload to reset state
                    continue
                
                page.wait_for_load_state('networkidle')

                # --- Pagination and Scraping Loop ---
                while True:
                    ngo_rows_locator = page.locator("//table[starts-with(@id, 'pn_id_')]/descendant::tbody/tr")
                    try:
                        ngo_rows_locator.first.wait_for(timeout=5000)
                        row_count = ngo_rows_locator.count()
                        print(f"    Found {row_count} NGOs on this page.")
                    except Exception:
                        print("    No NGOs found on this page or table did not load.")
                        break

                    for i in range(row_count):
                        # Re-locate rows each time because DOM changes after navigating back
                        current_row = page.locator("//table[starts-with(@id, 'pn_id_')]/descendant::tbody/tr").nth(i)
                        ngo_name_in_row = current_row.locator("td").nth(1).inner_text()
                        
                        try:
                            # Click the link to go to the details page
                            current_row.locator("td a").click()
                            page.wait_for_load_state('domcontentloaded')

                            # Scrape details
                            ngo_data = scrape_ngo_details(page)
                            
                            # Insert into DB
                            ngo_collection.insert_one(ngo_data)
                            print(f"    💾 Saved '{ngo_name_in_row}' to database.")
                            
                            # Go back to the results page
                            page.go_back()
                            page.wait_for_load_state('domcontentloaded')

                        except Exception as e:
                            print(f"    Could not process NGO '{ngo_name_in_row}'. Error: {e}")
                            # If an error occurs, go back to results to continue
                            page.go_back()
                            page.wait_for_load_state('domcontentloaded')
                    
                    # Check for and click the 'Next' button for pagination
                    next_button = page.locator('button.p-paginator-next:not(.p-disabled)')
                    if next_button.count() > 0:
                        print("    Navigating to next page...")
                        next_button.click()
                        page.wait_for_load_state('networkidle')
                    else:
                        print("    No more pages. Finished district.")
                        break
        
        end_time = time.time()
        print(f"\n--- Scraping Complete ---")
        print(f"Total Time Taken: {(end_time - start_time) / 60:.2f} minutes")
        browser.close()

if __name__ == "__main__":
    run_playwright()
