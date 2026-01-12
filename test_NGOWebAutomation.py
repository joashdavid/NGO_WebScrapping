import datetime
from urllib import response
from xml.parsers.expat import model
import pytest
from playwright.sync_api import sync_playwright
import os
from dotenv import load_dotenv
from datetime import datetime
import time
import os
import google.generativeai as genai
from PIL import Image

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=api_key)
print(api_key)
def run_playwright():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto('https://ngodarpan.gov.in/#/search-ngo')
        page.wait_for_load_state('load')
        element = page.locator("//div[@class='captcha-text']")
        # element = page.locator("//p-button[@class='p-element']")
        element.wait_for(state="visible")
        # Generate timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        ImagePath=rf"C:\Users\Joash B\Documents\PythonWithPlayWright\CaptchaImage\CaptchaImageelement{timestamp}.png"
        element.screenshot(path=ImagePath)
        image = Image.open(ImagePath)
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(
    [
        "Extract and return ONLY the text visible in this image.",
        image
    ]
    )
        # CaptchaText=response.candidates[0].content.strip()  
        CaptchaText=response.text.strip()  
        print(response.text)        
        # print(page.title())

        #dropdown handling NGO Regristration state
        page.click('//p-dropdown[@optionlabel="stateName"]/div/div[@role="button"]')
        time.sleep(1)
        page.wait_for_selector('#pn_id_17_list')
        NGO_RegristrationState_options = page.locator('//ul[@id="pn_id_17_list"]//li[@role="option"]')
        time.sleep(1)
        NGO_RegristrationState_names = []
        count = NGO_RegristrationState_options.count()
        for i in range(count):
            text = NGO_RegristrationState_options.nth(i).inner_text().strip()
            NGO_RegristrationState_names.append(text)
        print(NGO_RegristrationState_names)
        page.get_by_role("option", name=NGO_RegristrationState_names[2]).click()
        
        # dropdown handling NGO Regristration district
        page.click('//p-dropdown[@optionlabel="districtName"]/div/div[@role="button"]')
        time.sleep(1)
        page.wait_for_selector('#pn_id_20_list')
        time.sleep(1)
        NGO_RegristrationState_district_options = page.locator('//ul[@id="pn_id_20_list"]//li[@role="option"]')
        NGO_RegristrationState_district_names = []
        count = NGO_RegristrationState_district_options.count()
        for i in range(count):
            text = NGO_RegristrationState_district_options.nth(i).inner_text().strip()
            NGO_RegristrationState_district_names.append(text)
        print(NGO_RegristrationState_district_names)
        page.get_by_role("option", name=NGO_RegristrationState_district_names[2]).click()
         # dropdown handling Sector
        page.click('//p-multiselect[@inputid="sectors"]/div/descendant::chevrondownicon')
        time.sleep(0.5)
        page.wait_for_selector('((//div[@id="pn_id_21_list"]/div)[1]/div)[1]/div[@role="checkbox"]')
        page.click('((//div[@id="pn_id_21_list"]/div)[1]/div)[1]/div[@role="checkbox"]')
        time.sleep(1)
        # dropdown handling NPO Type
        page.click('//p-multiselect[@inputid="ngoTypes"]/div/descendant::chevrondownicon')
        time.sleep(0.5)
        page.wait_for_selector('((//div[@id="pn_id_22_list"]/div)[1]/div)[1]/div[@role="checkbox"]')
        page.click('((//div[@id="pn_id_22_list"]/div)[1]/div)[1]/div[@role="checkbox"]')
        time.sleep(0.5)
        page.click('(//div[@id="pn_id_22_list"]/div)[1]/button[@aria-label="Close"]')
        #Enter Captcha Text
        page.fill('//input[@id="captchaInput"]', CaptchaText)
        time.sleep(1)
        page.click('//p-button[@label="Search"]/button')
        time.sleep(2)
        Total_NGO_Records=page.locator('//span[@class="p-paginator-pages ng-star-inserted"]/button')
        print(Total_NGO_Records.count())
        page.click(f'//span[@class="p-paginator-pages ng-star-inserted"]/button[@aria-label="{Total_NGO_Records.count()}"]')
        browser.close()

if __name__ == "__main__":
    run_playwright()