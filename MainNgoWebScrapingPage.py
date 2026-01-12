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

def solve_and_submit_captcha(page, max_retries=7):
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
        time.sleep(2)
        try:
            captcha_error.wait_for(state="visible", timeout=2000)
            print("Invalid captcha detected, retrying...")
            continue
        except:
            print("✅ Captcha accepted")
            return True
    raise Exception("Failed captcha after multiple attempts")

def get_dropdown_options(page, dropdown_xpath, list_id):
    """Return list of text from a dropdown element."""
    page.click(dropdown_xpath)
    time.sleep(1)
    # page.wait_for_selector(f'#{list_id}')
    options_locator = page.locator(f'//ul[starts-with(@id, "{list_id}")]//li[@role="option"]')
    time.sleep(1)
    return [options_locator.nth(i).inner_text().strip() for i in range(options_locator.count())]

def NGO_Details(page):
    #NGO Details
        NGOname = page.locator("(//span[@class='title'])[1]"
        ).inner_text().strip()
        print(f"NGO Name: {NGOname}")

        darpan_id = page.locator("(//span[normalize-space()='DARPAN ID']/..)[1]"
        ).inner_text().replace("DARPAN ID", "").strip()
        print(f"Darpan ID: {darpan_id}")

        DARPAN_Registration_Date = page.locator("(//span[normalize-space()='DARPAN Registration Date']/..)[1]"
        ).inner_text().replace("DARPAN Registration Date", "").strip()
        print(f"Darpan Registration Date: {DARPAN_Registration_Date}")
        NPO_Contact_Mobile_No = page.locator("(//span[normalize-space()='NPO Contact Mobile No.']/..)[1]"
        ).inner_text().replace("NPO Contact Mobile No.", "").strip()
        print(f"NPO Contact Mobile No: {NPO_Contact_Mobile_No}")
        # office bearer details
        office_bearers = []
        rows = page.locator(
            "((//th[text()='Name'])[1]/../../tr)[position() > 1]"
        )
        row_count = rows.count()
        print("Total office bearers:", row_count)
        for i in range(1, row_count + 1):
            name = page.locator(
                f"((//th[text()='Name'])[1]/../../tr)[position() > 1][{i}]/td[1]"
            ).inner_text().strip()
            designation = page.locator(
                f"((//th[text()='Name'])[1]/../../tr)[position() > 1][{i}]/td[2]"
            ).inner_text().strip()
            office_bearers.append({
        "name": name,
        "designation": designation,
        "phone": NPO_Contact_Mobile_No
    })
        print(office_bearers)
        #Registered Details
        Registered_With = page.locator("(//span[normalize-space()='Registered With']/..)[1]"
        ).inner_text().replace("Registered With", "").strip()
        print(f"Registered With: {Registered_With}")

        Type_of_NPO = page.locator("(//span[normalize-space()='Type of NPO']/..)[1]"
        ).inner_text().replace("Type of NPO", "").strip()
        print(f"Type of NPO: {Type_of_NPO}")

        Registration_No = page.locator("(//span[normalize-space()='Registration No']/..)[1]"
        ).inner_text().replace("Registration No", "").strip()
        print(f"Registration No: {Registration_No}")

        Act_name = page.locator("(//span[normalize-space()='Act name']/..)[1]"
        ).inner_text().replace("Act name", "").strip()
        print(f"Act Name: {Act_name}")

        City_of_Registration = page.locator("(//span[normalize-space()='City of Registration']/..)[1]"
        ).inner_text().replace("City of Registration", "").strip()
        print(f"City of Registration: {City_of_Registration}")

        State_of_Registration = page.locator("(//span[normalize-space()='State of Registration']/..)[1]"
        ).inner_text().replace("State of Registration", "").strip()
        print(f"State of Registration: {State_of_Registration}")

        Date_of_Registration = page.locator("(//span[normalize-space()='Date of Registration (Society / Trust / Entity)']/..)[1]"
        ).inner_text().replace("Date of Registration (Society / Trust / Entity)", "").strip()
        print(f"Date of Registration: {Date_of_Registration}")
        
        #Contact Details
        Address = page.locator("(//span[normalize-space()='Address']/..)[1]"
        ).inner_text().replace("Address", "").strip()
        print(f"Address: {Address}")
        
        #NPO Contact Details
        page.click("(//span[normalize-space()='NPO Contact Email']/..)[1]/a")
        time.sleep(1)
        NPO_Contact_Email = page.locator("(//span[normalize-space()='NPO Contact Email']/..)[1]"
        ).inner_text().replace("NPO Contact Email", "").strip()
        print(f"NPO Contact Email: {NPO_Contact_Email}")
        email = NPO_Contact_Email.replace("[at]", "@").replace("[dot]", ".")
        print(email)

        # NPO_Contact_Mobile_No = page.locator("(//span[normalize-space()='NPO Contact Mobile No.']/..)[1]"
        # ).inner_text().replace("NPO Contact Mobile No.", "").strip()
        # print(f"NPO Contact Mobile No: {NPO_Contact_Mobile_No}")

        Website_Url = page.locator("(//span[normalize-space()='Website Url']/..)[1]"
        ).inner_text().replace("Website Url", "").strip()
        print(f"Website Url: {Website_Url}")
        
        #Working Sector Details
        Primary_Sectors = page.locator("(//span[normalize-space()='Primary Sectors']/..)[1]"
        ).inner_text().replace("Primary Sectors", "").strip()
        print(f"Primary Sectors: {Primary_Sectors}")

        Secondary_Sectors = page.locator("(//span[normalize-space()='Secondary Sectors']/..)[1]"
        ).inner_text().replace("Secondary Sectors", "").strip()
        print(f"Secondary Sectors: {Secondary_Sectors}")

        Operational_Area_States = page.locator("(//span[normalize-space()='Operational Area - District']/..)[1]"
        ).inner_text().replace("Operational Area - District", "").strip()
        print(f"Operational Area - District: {Operational_Area_States}")
        ngo_record = {
            "Darpan_ID": darpan_id,
            "Name": NGOname,
            "DARPAN_Registration_Date": DARPAN_Registration_Date,
            "Office_Bearers": office_bearers,
            "Registered_With": Registered_With,
            "Type_of_NPO": Type_of_NPO,
            "Registration_No": Registration_No,
            "Act_name": Act_name,
            "City_of_Registration": City_of_Registration,
            "State_of_Registration": State_of_Registration,
            "Date_of_Registration": Date_of_Registration,
            "Address": Address,
            "NPO_Contact_Email": email,
            "NPO_Contact_Mobile_No": NPO_Contact_Mobile_No,
            "Website_Url": Website_Url,
            "Primary_Sectors": Primary_Sectors,
            "Secondary_Sectors": Secondary_Sectors,
            "Operational_Area_States": Operational_Area_States
        }
        return ngo_record

def run_playwright():
    with sync_playwright() as p:
        start_time = time.time()
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto('https://ngodarpan.gov.in/#/search-ngo')
        page.wait_for_load_state('load')
         # Sector multi-select
        page.click('//p-multiselect[@inputid="sectors"]/div/descendant::chevrondownicon')
        time.sleep(0.5)
         # page.wait_for_selector('((//div[@id="pn_id_21_list"]/div)[1]/div)[1]/div[@role="checkbox"]')
        # page.click('((//div[@id="pn_id_21_list"]/div)[1]/div)[1]/div[@role="checkbox"]')
        page.click("((//div[contains(@id, 'pn_id_')]/div)[6]/div)[1]/div[@role='checkbox']")
        time.sleep(1)
    
         # NPO Type multi-select
        page.click('//p-multiselect[@inputid="ngoTypes"]/div/descendant::chevrondownicon')
        time.sleep(0.5)
        # page.wait_for_selector('((//div[@id="pn_id_22_list"]/div)[1]/div)[1]/div[@role="checkbox"]')
        # page.click('((//div[@id="pn_id_22_list"]/div)[1]/div)[1]/div[@role="checkbox"]')
        page.click("((//div[contains(@id, 'pn_id_')]/div)[9]/div)[1]")
        time.sleep(0.5)
        # page.click('(//div[@id="pn_id_22_list"]/div)[1]/button[@aria-label="Close"]')
        page.click("((//div[contains(@id, 'pn_id_')]/div)[9]/button)")
        # NGO Registration State dropdown
        state_names = get_dropdown_options(
            page, 
            '//p-dropdown[@optionlabel="stateName"]/div/div[@role="button"]', 
            'pn_id_'
        )
        print(state_names)
        for i in range(len(state_names)):
            try:
                page.get_by_role("option", name=state_names[i]).click(timeout=2000)
            except Exception as e:
                page.click('//p-dropdown[@optionlabel="stateName"]/div/div[@role="button"]')
                page.get_by_role("option", name=state_names[i]).click(timeout=2000)
             # NGO Registration District dropdown
            district_names = get_dropdown_options(
            page,
            '//p-dropdown[@optionlabel="districtName"]/div/div[@role="button"]',
            'pn_id_'
        )
            print(district_names)
            for j in range(len(district_names)):
                try:
                    page.get_by_role("option", name=district_names[j]).click(timeout=2000)
                except Exception as e:
                    page.click('//p-dropdown[@optionlabel="districtName"]/div/div[@role="button"]')
                    page.get_by_role("option", name=district_names[j]).click(timeout=2000)
        
                 # Enter captcha and search
                solve_and_submit_captcha(page, max_retries=5)
                time.sleep(1)
         
                 # Pagination
                total_pages = page.locator('//span[@class="p-paginator-pages ng-star-inserted"]/button')
                pagination_TotalCount=total_pages.count()
                for page_number in range(1, pagination_TotalCount + 1):
                     print(total_pages.count())
                     page.click(f'//span[@class="p-paginator-pages ng-star-inserted"]/button[@aria-label="{page_number}"]')
                     time.sleep(1)
                     #NGO Data List per state and district
                     ngo_data_rows = page.locator("//table[starts-with(@id, 'pn_id_')]/descendant::tbody/tr")
                     total_ngo_on_current_page = ngo_data_rows.count()
                     print(f"Total NGOs on current page: {total_ngo_on_current_page}")
                     for ngo_index in range(1, total_ngo_on_current_page + 1):
                         print(f"Processing NGO {ngo_index} on page {page_number}")
                         page.click(f"(//table[starts-with(@id, 'pn_id_')]/descendant::tbody/tr)[{ngo_index}]/td[2]/a")
                         time.sleep(1)
                         ngo_record = NGO_Details(page)
                         ngo_collection.insert_one(ngo_record)
                         page.click("//span[text()='Back']/ancestor::button")
                         page.wait_for_selector('//input[@id="captchaInput"]', timeout=10000)

        End_time = time.time()
        print(f"Total Time Taken: {End_time - start_time} seconds")
        browser.close()
if __name__ == "__main__":
    run_playwright()