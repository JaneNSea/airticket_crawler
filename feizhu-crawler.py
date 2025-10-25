from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.chrome.service import Service
# 如果需要自动管理webdriver，请先安装: pip install webdriver-manager
# from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import time
import re
import json
import urllib.parse

def extract_price_from_element(element, driver):
    """专门用于提取价格的函数，处理各种可能的价格格式"""
    try:
        # 直接获取文本
        text = element.text.strip()
        if text and ('¥' in text or '元' in text):
            return text
            
        # 检查是否有子元素em
        try:
            em_element = element.find_element(By.TAG_NAME, "em")
            if em_element and em_element.text.strip():
                return em_element.text.strip()
        except:
            pass
        
        # 尝试查找具有特定类名的价格元素 - 适用于 <span class="J_FlightListPrice">380</span>
        try:
            price_element = element.find_element(By.CLASS_NAME, "J_FlightListPrice")
            if price_element and price_element.text.strip():
                price_text = price_element.text.strip()
                # 如果没有货币符号，添加一个
                if '¥' not in price_text and '元' not in price_text:
                    return f"¥{price_text}"
                return price_text
        except:
            # 尝试在父元素中查找价格元素
            try:
                price_element = element.find_element(By.XPATH, "./ancestor::*//*[contains(@class, 'J_FlightListPrice')]")
                if price_element and price_element.text.strip():
                    price_text = price_element.text.strip()
                    if '¥' not in price_text and '元' not in price_text:
                        return f"¥{price_text}"
                    return price_text
            except:
                pass
            
        # 获取元素的完整HTML
        html = element.get_attribute('outerHTML')
        # 从HTML中提取价格 - 包括J_FlightListPrice类的情况
        price_match = re.search(r'¥\s*(\d+)|class="J_FlightListPrice">(\d+)<', html)
        if price_match:
            price = price_match.group(1) or price_match.group(2)
            return f"¥{price}"
            
        # 尝试获取元素的所有子元素
        child_elements = element.find_elements(By.XPATH, ".//*")
        for child in child_elements:
            child_text = child.text.strip()
            if child_text and ('¥' in child_text or '元' in child_text or child.get_attribute('class') == 'J_FlightListPrice'):
                return '¥' + child_text if '¥' not in child_text and '元' not in child_text else child_text
                
        # 如果以上方法都失败，尝试执行JavaScript获取内容
        js_content = driver.execute_script("return arguments[0].textContent", element)
        if js_content and ('¥' in js_content or '元' in js_content or re.search(r'\d{2,}', js_content)):
            price_match = re.search(r'¥\s*(\d+)|(\d{2,})', js_content)
            if price_match:
                price = price_match.group(1) or price_match.group(2)
                return f"¥{price}"
        
        return None
    except Exception as e:
        print(f"提取价格时出错: {e}")
        return None

with open("crawler_config.json", "r", encoding="utf-8") as f:
    data=json.load(f)
# 读取输入（示例）
origin_city_code = urllib.parse.quote(data.get("origin_city_code").encode('gbk'))  # 出发城市机场代码，如上海虹桥"%B1%B1%BE%A9"
dest_city_code = urllib.parse.quote(data.get("dest_city_code").encode('gbk'))    # 到达城市机场代码，如北京首都, "%C9%CF%BA%A3"
flight_date = data.get("flight_date")  # 航班日期, 如"2025-09-04"

# 构建目标URL（根据你提供的示例格式）
# Convert city codes to their encoded form (this assumes origin_city_code and dest_city_code are actually city names now)
flight_url = f"https://sjipiao.fliggy.com/homeow/trip_flight_search.htm?searchBy=&ttid=&tripType=0&depCityName={origin_city_code}&depCity=&arrCityName={dest_city_code}&arrCity=&depDate={flight_date}&arrDate="

# 设置Chrome选项
chrome_options = webdriver.ChromeOptions()
# chrome_options.add_argument('--headless')  # 调试时建议不使用无头模式，以便查看实际页面

# 基本设置
chrome_options.add_argument('--disable-gpu')
chrome_options.add_argument('--no-sandbox')
chrome_options.add_argument('--disable-dev-shm-usage')

# 设置窗口尺寸为常见笔记本电脑分辨率，避免响应式设计问题
chrome_options.add_argument('--window-size=1366,768')

# 使用更真实的用户代理
chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.7258.155 Safari/537.36')

# 禁用自动化标志，降低被网站检测为爬虫的可能性
chrome_options.add_experimental_option('excludeSwitches', ['enable-automation'])
chrome_options.add_experimental_option('useAutomationExtension', False)

# 禁用保存凭证提示
prefs = {
    "credentials_enable_service": False,
    "profile.password_manager_enabled": False,
    # 禁用图片加载可提高速度（如果不需要图片数据）
    # "profile.managed_default_content_settings.images": 2,
}
chrome_options.add_experimental_option("prefs", prefs)

# 初始化WebDriver
# 如果您使用的是较新版本的Selenium，请使用以下方式初始化
# 如果已安装webdriver-manager，可以使用：
# driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
# 否则，直接使用：
driver = webdriver.Chrome(options=chrome_options)  # 使用系统中已有的chromedriver

# 创建列表存储所有航班信息
all_flights_data = []

try:
    # 打开目标网页
    driver.get(flight_url)
    print(f"正在访问页面: {flight_url}")
    
    # 给页面充分的时间加载 - 这对于AJAX加载的内容特别重要
    print("等待页面初始加载...")
    time.sleep(5)  # 先等待5秒钟让页面基本加载完成

    # 创建一个更长的等待时间和忽略特定异常的WebDriverWait
    wait = WebDriverWait(driver, 30, poll_frequency=1, 
                         ignored_exceptions=[StaleElementReferenceException])
    
    # 先截图保存当前页面，帮助调试
    driver.save_screenshot("flight_page.png")
    print(f"页面截图已保存为 flight_page.png")
    
    # 打印页面标题和URL，确认我们在正确的页面上
    print(f"当前页面标题: {driver.title}")
    print(f"当前URL: {driver.current_url}")
    
    # 尝试多种可能的选择器，从通用到特定
    possible_container_selectors = [
        ".flight-list-box",
        ".flight-lists-container", 
        ".flight-list", 
        ".list-container",
        ".flight-result",
        "div[class*='flight']",  # 包含'flight'的div
        "div[class*='list']"     # 包含'list'的div
    ]
    
    container_found = False
    for selector in possible_container_selectors:
        try:
            print(f"尝试定位容器选择器: {selector}")
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
            print(f"✓ 找到匹配的容器: {selector}")
            container_found = True
            break
        except TimeoutException:
            print(f"× 未找到容器: {selector}")
            continue
    
    if not container_found:
        print("警告: 无法找到航班列表容器，将尝试直接查找航班项")
    
    # 给页面额外时间完全加载和渲染JavaScript内容
    print("等待页面完全加载...")
    time.sleep(5)
    
    # 尝试多种可能的航班项选择器
    possible_flight_item_selectors = [
        ".flight-item-tr",
        ".flight-item", 
        ".list-item",
        "div[class*='flight-item']",
        "div[class*='flight']",
        ".flight-list-item",
        "li[class*='flight']",
        "div[data-v-0b63ee32]",  # 尝试匹配特定的data-v属性
        "*[data-v-0b63ee32]",    # 任何带有data-v-0b63ee32属性的元素
        "div[class*='item']"
    ]
    
    flight_items = []
    for selector in possible_flight_item_selectors:
        try:
            print(f"尝试定位航班项选择器: {selector}")
            items = driver.find_elements(By.CSS_SELECTOR, selector)
            if items:
                print(f"✓ 找到 {len(items)} 个航班项，使用选择器: {selector}")
                flight_items = items
                break
            else:
                print(f"× 使用选择器 {selector} 未找到航班项")
        except Exception as e:
            print(f"查找选择器 {selector} 时出错: {e}")
            continue

    if not flight_items:
        print("未找到航班条目。请检查选择器或页面内容。")
        print("当前页面源代码片段:", driver.page_source[:1000])  # 打印部分源码辅助调试

    # 如果没有找到航班项，尝试打印页面源代码帮助调试
    if not flight_items:
        print("未找到航班项，打印完整页面源代码以供调试...")
        with open("page_source.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        print("页面源代码已保存到 page_source.html")
        
        # 尝试一次最后的查找尝试 - 查找任何包含价格信息的元素
        try:
            price_elements = driver.find_elements(By.XPATH, "//*[contains(text(), '¥') or contains(text(), '元')]")
            if price_elements:
                print(f"找到了 {len(price_elements)} 个可能包含价格的元素")
                for i, elem in enumerate(price_elements[:5]):  # 仅打印前5个
                    print(f"潜在价格元素 {i+1}: {elem.text}")
        except Exception as e:
            print(f"尝试查找价格元素时出错: {e}")
    
    # 遍历每个航班项并提取信息
    for i, flight_item in enumerate(flight_items):
        try:
            print(f"\n处理航班项 #{i+1}:")
            
            # 获取当前航班项的HTML，帮助分析结构
            item_html = flight_item.get_attribute('outerHTML')
            print(f"航班项HTML片段: {item_html[:100]}...")  # 只显示前100个字符
            
            # 调试: 查找所有可能包含价格的元素
            try:
                print("调试 - 查找所有可能包含价格的元素:")
                price_candidates = flight_item.find_elements(By.XPATH, ".//*[contains(text(), '¥') or contains(@class, 'price')]")
                for idx, elem in enumerate(price_candidates[:5]):  # 只显示前5个
                    elem_html = elem.get_attribute('outerHTML')
                    elem_text = elem.text.strip()
                    print(f"  价格候选 #{idx+1}: 文本='{elem_text}', HTML={elem_html[:100]}...")
            except Exception as debug_err:
                print(f"调试价格元素时出错: {debug_err}")
            
            # 使用多个可能的选择器尝试提取航空公司信息
            airline_name = "未知航空公司"
            for selector in ['.J_line J_TestFlight','p.flight-item-name', '.airline-name', '.carrier-name', '.flight-name', 
                             'div[class*="airline"]', 'span[class*="carrier"]']:
                try:
                    airline_element = flight_item.find_element(By.CSS_SELECTOR, selector)
                    if airline_element and airline_element.text.strip():
                        airline_name = airline_element.text.strip()
                        print(f"找到航空公司: {airline_name}，使用选择器: {selector}")
                        break
                except NoSuchElementException:
                    continue
            
            # 尝试多种可能的选择器提取起飞时间
            departure_time = "未知时间"
            for selector in ['.flight-time-deptime','.depart-time strong', '.departure-time', '.time-depart', 
                            'div[class*="time"] strong', '*[class*="depart"] strong', 
                            '.time', 'strong', '*[class*="time"]']:
                try:
                    time_element = flight_item.find_element(By.CSS_SELECTOR, selector)
                    if time_element and time_element.text.strip():
                        departure_time = time_element.text.strip()
                        print(f"找到起飞时间: {departure_time}，使用选择器: {selector}")
                        break
                except NoSuchElementException:
                    continue
                
            # 尝试从整个航班项文本中提取时间 (正则表达式匹配时间格式)
            if departure_time == "未知时间":
                try:
                    item_text = flight_item.text
                    time_match = re.search(r'(\d{1,2}:\d{2})', item_text)
                    if time_match:
                        departure_time = time_match.group(1)
                        print(f"通过正则表达式找到起飞时间: {departure_time}")
                except Exception as e:
                    print(f"尝试通过正则表达式提取时间时出错: {e}")
            
            # 尝试精确匹配价格容器结构
            price = "未知价格"
            
            # 首先尝试完全匹配您提供的结构
            selectors_with_priority = [
                # 完全匹配您提供的结构
                'strong[data-v-0b63ee32] em[data-v-0b63ee32]',  # 完全匹配 <strong data-v-0b63ee32=""><em data-v-0b63ee32="">¥700</em>
                'strong em',                            # 匹配 <strong><em>¥700</em></strong>
                'strong[data-v-0b63ee32]',              # 带有data属性的strong
                'strong em:first-child',                # 匹配第一个em子元素
                'em[data-v-0b63ee32]',                  # 带有特定data属性的em
                'em',                                   # 直接匹配em
                '.price em',                            # 常见的价格选择器
                '*[class*="price"] em',                 # 包含price的容器中的em
                '*[class*="price"]',                    # 包含price的任何元素
                '*[class*="amount"]',                   # 包含amount的元素
            ]
            
            # 使用专门的价格提取函数
            for selector in selectors_with_priority:
                try:
                    price_elements = flight_item.find_elements(By.CSS_SELECTOR, selector)
                    for price_element in price_elements:
                        extracted_price = extract_price_from_element(price_element, driver)
                        if extracted_price:
                            price = extracted_price
                            print(f"使用专门函数找到价格: {price}，选择器: {selector}")
                            break
                    if price != "未知价格":
                        break
                except Exception as e:
                    print(f"使用选择器'{selector}'查找价格时出错: {e}")
                    continue
                
            # 如果上述方法未找到价格，尝试您提供的精确结构
            if price == "未知价格":
                try:
                    # 尝试完全匹配您提供的HTML结构
                    xpath = ".//strong[@data-v-0b63ee32]//em[@data-v-0b63ee32]"
                    price_elements = flight_item.find_elements(By.XPATH, xpath)
                    
                    if not price_elements:
                        # 尝试更宽松的匹配
                        xpath = ".//strong//em[contains(text(), '¥')]"
                        price_elements = flight_item.find_elements(By.XPATH, xpath)
                    
                    if price_elements:
                        for elem in price_elements:
                            extracted_price = extract_price_from_element(elem, driver)
                            if extracted_price:
                                price = extracted_price
                                print(f"使用精确XPath找到价格: {price}")
                                break
                except Exception as e:
                    print(f"尝试使用精确结构提取价格时出错: {e}")
                
            # 如果仍未找到价格，尝试从整个HTML中提取
            if price == "未知价格":
                try:
                    item_html = flight_item.get_attribute('outerHTML')
                    price_match = re.search(r'<em[^>]*>¥(\d+)<\/em>', item_html)
                    if price_match:
                        price = f"¥{price_match.group(1)}"
                        print(f"通过HTML正则表达式找到价格: {price}")
                except Exception as e:
                    print(f"尝试通过HTML正则表达式提取价格时出错: {e}")
                    
            # 最后尝试从整个航班项文本中提取价格
            if price == "未知价格":
                try:
                    item_text = flight_item.text
                    price_match = re.search(r'¥\s*(\d+)', item_text)
                    if price_match:
                        price = f"¥{price_match.group(1)}"
                        print(f"通过文本正则表达式找到价格: {price}")
                except Exception as e:
                    print(f"尝试通过文本正则表达式提取价格时出错: {e}")

            # 将提取的数据存入字典
            flight_info = {
                "Airline": airline_name,
                "Departure_Time": departure_time,
                "Price": price,
                "Date": flight_date,
                "Route": f"{data.get('origin_city_code')}-{data.get('dest_city_code')}"
            }
            all_flights_data.append(flight_info)
            print(f"成功提取航班数据: {flight_info}")

        except Exception as e:
            print(f"处理航班项 #{i+1} 时出错: {e}")
            continue  # 跳过当前航班项，继续下一个

except Exception as e:
    print(f"爬取过程中发生错误: {e}")
    print("保存当前页面截图和源码以供调试...")
    try:
        # 保存当前页面截图
        driver.save_screenshot("error_screenshot.png")
        print("错误截图已保存为 error_screenshot.png")
        
        # 保存当前页面源码
        with open("error_page_source.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        print("错误页面源码已保存为 error_page_source.html")
    except Exception as save_err:
        print(f"尝试保存调试信息时出错: {save_err}")
finally:
    # 关闭浏览器
    try:
        driver.quit()
        print("浏览器已关闭。")
    except Exception as quit_err:
        print(f"关闭浏览器时发生错误: {quit_err}")

# 检查是否抓取到数据
if all_flights_data:
    # 创建DataFrame
    df = pd.DataFrame(all_flights_data)
    
    # 定义输出文件名
    excel_filename = f"feizhu_flight_prices.xlsx"
    
    # 保存到Excel文件
    try:
        df.to_excel(excel_filename, index=False, engine='openpyxl')
        print(f"数据已成功保存到 {excel_filename}")
        print(f"\n共抓取到 {len(all_flights_data)} 条航班信息。")
        print(df.to_string(index=False))  # 在控制台打印数据
    except Exception as e:
        print(f"保存Excel文件时出错: {e}")
else:
    print("未提取到任何航班数据，无法创建Excel文件。")