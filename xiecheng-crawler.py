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
            
        # 获取元素的完整HTML
        html = element.get_attribute('outerHTML')
        # 从HTML中提取价格
        price_match = re.search(r'¥\s*(\d+)', html)
        if price_match:
            return f"¥{price_match.group(1)}"
            
        # 尝试获取元素的所有子元素
        child_elements = element.find_elements(By.XPATH, ".//*")
        for child in child_elements:
            child_text = child.text.strip()
            if child_text and ('¥' in child_text or '元' in child_text):
                return child_text
                
        # 如果以上方法都失败，尝试执行JavaScript获取内容
        js_content = driver.execute_script("return arguments[0].textContent", element)
        if js_content and ('¥' in js_content or '元' in js_content):
            price_match = re.search(r'¥\s*(\d+)', js_content)
            if price_match:
                return f"¥{price_match.group(1)}"
        
        return None
    except Exception as e:
        print(f"提取价格时出错: {e}")
        return None

with open("crawler_config.json", "r", encoding="utf-8") as f:
    data=json.load(f)
# 用户输入（示例）
# 读取输入（示例）
airport_mapping = {
    # 主要城市
    "上海": "SHA",
    "北京": "PEK",
    "广州": "CAN", 
    "深圳": "SZX",
    "成都": "CTU",
    "杭州": "HGH",
    "重庆": "CKG",
    "西安": "XIY",
    "南京": "NKG",
    "武汉": "WUH",
    "天津": "TSN",
    "青岛": "TAO",
    "厦门": "XMN",
    "长沙": "CSX",
    "昆明": "KMG",
    "郑州": "CGO",
    "三亚": "SYX",
    "大连": "DLC",
    "济南": "TNA",
    "福州": "FOC",
    "哈尔滨": "HRB",
    "沈阳": "SHE",
    "长春": "CGQ",
    "海口": "HAK",
    "乌鲁木齐": "URC",
    "贵阳": "KWE",
    "南宁": "NNG",
    "合肥": "HFE",
    "太原": "TYN",
    "石家庄": "SJW",
    "呼和浩特": "HET",
    "拉萨": "LXA",
    "银川": "INC",
    "兰州": "LHW",
    "西宁": "XNN"
}
origin_city = data.get("origin_city_code")
dest_city = data.get("dest_city_code")
origin_city_code =airport_mapping.get(origin_city)  # 出发城市机场代码，如SHA
dest_city_code =airport_mapping.get(dest_city)    # 到达城市机场代码，如PEK
flight_date = data.get("flight_date")  # 航班日期, 如"2025-09-04"

# 构建目标URL（根据你提供的示例格式）
flight_url = f"https://flights.ctrip.com/online/list/oneway-{origin_city_code}-{dest_city_code}0?_=1&depdate={flight_date}&cabin=Y_S_C_F&containstax=1"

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
    time.sleep(10)  # 先等待5秒钟让页面基本加载完成

    # 边滚动边获取内容的函数
    def scroll_and_collect_flights():
        """边滚动边获取内容，确保懒加载的内容都被加载"""
        collected_flights = []
        last_height = driver.execute_script("return document.body.scrollHeight")
        scroll_position = 0
        scroll_step = 500  # 每次滚动500像素
        
        print("开始边滚动边获取内容...")
        
        while True:
            # 滚动到当前位置
            driver.execute_script(f"window.scrollTo(0, {scroll_position});")
            time.sleep(2)  # 等待内容加载
            
            # 获取当前视窗内的航班信息
            current_flights = get_visible_flights()
            if current_flights:
                print(f"在滚动位置 {scroll_position} 处发现 {len(current_flights)} 个航班")
                collected_flights.extend(current_flights)
            
            # 增加滚动位置
            scroll_position += scroll_step
            
            # 检查是否到达页面底部
            current_height = driver.execute_script("return document.body.scrollHeight")
            viewport_height = driver.execute_script("return window.innerHeight")
            
            if scroll_position >= current_height - viewport_height:
                # 到达底部，等待可能的新内容加载
                print("到达页面底部，等待新内容加载...")
                time.sleep(3)
                
                new_height = driver.execute_script("return document.body.scrollHeight")
                if new_height == current_height:
                    print("没有新内容加载，滚动完成")
                    break
                else:
                    print(f"页面高度从 {current_height} 增加到 {new_height}，继续滚动")
                    last_height = new_height
            
            # 防止无限循环
            if scroll_position > 50000:  # 最大滚动50000像素
                print("达到最大滚动距离，停止滚动")
                break
        
        return collected_flights

    def get_visible_flights():
        """获取当前视窗内可见的航班信息"""
        visible_flights = []
        
        # 尝试多种可能的航班项选择器
        possible_flight_item_selectors = [
            ".flight-box", 
            ".list-item",
            "div[class*='flight-item']",
            "div[class*='flight']",
            ".flight-list-item",
            "li[class*='flight']",
            "div[data-v-0b63ee32]",
            "*[data-v-0b63ee32]",
            "div[class*='item']"
        ]
        
        for selector in possible_flight_item_selectors:
            try:
                flight_items = driver.find_elements(By.CSS_SELECTOR, selector)
                if flight_items:
                    for item in flight_items:
                        # 检查元素是否在视窗内可见
                        if is_element_visible(item):
                            flight_data = extract_flight_data(item)
                            if flight_data and flight_data not in visible_flights:
                                visible_flights.append(flight_data)
                    break
            except Exception as e:
                continue
        
        return visible_flights

    def is_element_visible(element):
        """检查元素是否在当前视窗内可见"""
        try:
            # 获取元素位置和大小
            location = element.location
            size = element.size
            
            # 获取视窗大小和滚动位置
            viewport_height = driver.execute_script("return window.innerHeight")
            scroll_top = driver.execute_script("return window.pageYOffset")
            
            # 计算元素是否在视窗内
            element_top = location['y']
            element_bottom = element_top + size['height']
            viewport_top = scroll_top
            viewport_bottom = scroll_top + viewport_height
            
            # 元素至少部分可见
            return (element_bottom > viewport_top and element_top < viewport_bottom)
        except:
            return False

    def extract_flight_data(flight_item):
        """从航班元素中提取数据"""
        try:
            # 获取航空公司信息
            airline_name = "未知航空公司"
            for selector in ['.airline-name', '.carrier-name', '.flight-name', 
                             'div[class*="airline"]', 'span[class*="carrier"]']:
                try:
                    airline_element = flight_item.find_element(By.CSS_SELECTOR, selector)
                    if airline_element and airline_element.text.strip():
                        airline_name = airline_element.text.strip()
                        break
                except:
                    continue
            
            # 获取起飞时间
            departure_time = "未知时间"
            for selector in ['.depart-box', '.departure-time', '.time-depart', 
                            'div[class*="time"] strong', '*[class*="depart"] strong', 
                            '.time', 'strong', '*[class*="time"]']:
                try:
                    time_element = flight_item.find_element(By.CSS_SELECTOR, selector)
                    if time_element and time_element.text.strip():
                        departure_time = time_element.text.strip()
                        break
                except:
                    continue
            
            # 如果没找到时间，用正则表达式从文本中提取
            if departure_time == "未知时间":
                try:
                    item_text = flight_item.text
                    time_match = re.search(r'(\d{1,2}:\d{2})', item_text)
                    if time_match:
                        departure_time = time_match.group(1)
                except:
                    pass
            
            # 获取价格
            price = "未知价格"
            selectors_with_priority = [
                'strong[data-v-0b63ee32] em[data-v-0b63ee32]',
                'strong em',
                'strong[data-v-0b63ee32]',
                'em[data-v-0b63ee32]',
                'em',
                '.price em',
                '*[class*="price"] em',
                '*[class*="price"]',
                '*[class*="amount"]',
            ]
            
            for selector in selectors_with_priority:
                try:
                    price_elements = flight_item.find_elements(By.CSS_SELECTOR, selector)
                    for price_element in price_elements:
                        extracted_price = extract_price_from_element(price_element, driver)
                        if extracted_price:
                            price = extracted_price
                            break
                    if price != "未知价格":
                        break
                except:
                    continue
            
            # 如果还是没找到价格，尝试从整个文本中提取
            if price == "未知价格":
                try:
                    item_text = flight_item.text
                    price_match = re.search(r'¥\s*(\d+)', item_text)
                    if price_match:
                        price = f"¥{price_match.group(1)}"
                except:
                    pass
            
            # 返回航班数据
            flight_info = {
                "Airline": airline_name,
                "Departure_Time": departure_time,
                "Price": price,
                "Date": flight_date,
                "Route": f"{origin_city}-{dest_city}",
                "Element_ID": id(flight_item)  # 添加元素ID避免重复
            }
            
            return flight_info
            
        except Exception as e:
            print(f"提取航班数据时出错: {e}")
            return None

    # 执行边滚动边获取内容
    print("开始执行边滚动边获取内容...")
    collected_flight_data = scroll_and_collect_flights()
    
    # 去重处理（基于航空公司、时间、价格组合）
    unique_flights = []
    seen_flights = set()
    
    for flight in collected_flight_data:
        # 创建唯一标识符
        flight_key = f"{flight['Airline']}_{flight['Departure_Time']}_{flight['Price']}"
        if flight_key not in seen_flights:
            seen_flights.add(flight_key)
            # 移除Element_ID，不需要保存到文件
            flight_copy = flight.copy()
            flight_copy.pop('Element_ID', None)
            unique_flights.append(flight_copy)
    
    all_flights_data = unique_flights
    print(f"去重后共获取到 {len(all_flights_data)} 条唯一航班信息")

    # 先截图保存当前页面，帮助调试
    driver.save_screenshot("flight_page.png")
    print(f"页面截图已保存为 flight_page.png")
    
    # 打印页面标题和URL，确认我们在正确的页面上
    print(f"当前页面标题: {driver.title}")
    print(f"当前URL: {driver.current_url}")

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
    excel_filename = f"xiecheng_flight_prices.xlsx"
    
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