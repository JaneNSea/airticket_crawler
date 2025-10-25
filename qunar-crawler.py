from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.chrome.service import Service
import requests
# 如果需要自动管理webdriver，请先安装: pip install webdriver-manager
# from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import time
import re
import urllib.parse
import json

def extract_price_from_element(element, driver):
    """专门用于提取价格的函数，处理各种可能的价格格式，包括隐藏的价格元素"""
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
        
        # 处理特殊的价格结构 - 查找title属性中的价格
        title_match = re.search(r'title=["\'](\d+)["\']', html)
        if title_match:
            return f"¥{title_match.group(1)}"
            
        # 从HTML中提取价格
        price_match = re.search(r'¥\s*(\d+)', html)
        if price_match:
            return f"¥{price_match.group(1)}"
        
        # 尝试查找所有具有title属性的子元素
        title_elements = element.find_elements(By.XPATH, ".//*[@title]")
        for title_elem in title_elements:
            title_value = title_elem.get_attribute('title')
            if title_value and title_value.isdigit():
                return f"¥{title_value}"
                
        # 尝试获取元素的所有子元素
        child_elements = element.find_elements(By.XPATH, ".//*")
        for child in child_elements:
            child_text = child.text.strip()
            if child_text and ('¥' in child_text or '元' in child_text):
                return child_text
            
            # 检查子元素的title属性
            child_title = child.get_attribute('title')
            if child_title and child_title.isdigit():
                return f"¥{child_title}"
                
        # 如果以上方法都失败，尝试执行JavaScript获取内容
        js_content = driver.execute_script("return arguments[0].textContent", element)
        if js_content and ('¥' in js_content or '元' in js_content):
            price_match = re.search(r'¥\s*(\d+)', js_content)
            if price_match:
                return f"¥{price_match.group(1)}"
        
        # 最后尝试查找价格容器的直接父元素
        parent = driver.execute_script("return arguments[0].parentElement", element)
        if parent:
            parent_html = parent.get_attribute('outerHTML')
            title_match = re.search(r'title=["\'](\d+)["\']', parent_html)
            if title_match:
                return f"¥{title_match.group(1)}"
        
        return None
    except Exception as e:
        print(f"提取价格时出错: {e}")
        return None

with open("crawler_config.json", "r", encoding="utf-8") as f:
    data=json.load(f)

# URL编码参数
origin_city_code = urllib.parse.quote(data.get("origin_city_code"))
dest_city_code= urllib.parse.quote(data.get("dest_city_code"))
flight_date = data.get("flight_date")

# 完整URL，添加更多关键参数
flight_url = f"https://flight.qunar.com/site/oneway_list.htm?searchDepartureAirport={origin_city_code}&searchArrivalAirport={dest_city_code}&searchDepartureTime={flight_date}&nextNDays=0&startSearch=true&fromCode=BJS&toCode=SZX&from=flight_dom_search&lowestPrice=null"

# 设置Chrome选项
chrome_options = webdriver.ChromeOptions()
# chrome_options.add_argument('--headless')  # 调试时建议不使用无头模式，以便查看实际页面

# 基本设置
chrome_options.add_argument('--disable-gpu')
chrome_options.add_argument('--no-sandbox')
chrome_options.add_argument('--disable-dev-shm-usage')

# 设置窗口尺寸为常见笔记本电脑分辨率，避免响应式设计问题
chrome_options.add_argument('--window-size=1366,768')

# 添加更多模拟真实浏览器的设置
chrome_options.add_argument('--disable-blink-features=AutomationControlled')
chrome_options.add_argument('--disable-extensions')

# 模拟一个常规用户的完整 Chrome 设置
chrome_options.add_argument('--disable-infobars')
chrome_options.add_argument('--start-maximized')
chrome_options.add_argument('--ignore-certificate-errors')

# 使用更真实的用户代理（更新为最新常见版本）
chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36')

# 禁用自动化标志，降低被网站检测为爬虫的可能性
chrome_options.add_experimental_option('excludeSwitches', ['enable-automation'])
chrome_options.add_experimental_option('useAutomationExtension', False)

# 设置更多首选项以模拟真实用户
prefs = {
    "credentials_enable_service": False,
    "profile.password_manager_enabled": False,
    # 启用 JavaScript (确保已启用)
    "profile.default_content_setting_values.javascript": 1,
    # 启用 Cookies
    "profile.default_content_setting_values.cookies": 1,
    # 禁用保存历史
    "history.saving_disabled": True,
    # 允许所有站点的 JavaScript
    "profile.managed_default_content_settings.javascript": 1
}
chrome_options.add_experimental_option("prefs", prefs)

# 添加相关的 cookie 设置，模拟已登录或之前访问过的状态
# 这可以通过手动获取cookie后添加，但现在先不使用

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
    
    # 执行JavaScript来模拟滚动，触发懒加载的内容
    print("模拟页面滚动以触发懒加载内容...")
    try:
        # 缓慢滚动以模拟真实用户行为
        for i in range(5):  # 分5次滚动到底部
            driver.execute_script(f"window.scrollTo(0, {(i+1)*1000});")  # 每次滚动1000像素
            time.sleep(1)  # 每次滚动后暂停1秒
        
        # 滚回顶部
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(1)
    except Exception as e:
        print(f"执行滚动操作时出错: {e}")

    # 创建一个更长的等待时间和忽略特定异常的WebDriverWait
    wait = WebDriverWait(driver, 30, poll_frequency=1, 
                         ignored_exceptions=[StaleElementReferenceException])
    
    # 尝试点击一些页面上可能的过滤器或排序按钮，以确保内容被加载
    try:
        # 尝试点击默认排序按钮（可能会触发数据加载）
        default_sort = driver.find_elements(By.CSS_SELECTOR, "*[class*='sort']")
        if default_sort:
            print("尝试点击排序按钮以触发数据加载...")
            for elem in default_sort[:1]:  # 只尝试点击第一个匹配的元素
                try:
                    elem.click()
                    time.sleep(2)  # 点击后等待内容更新
                except:
                    pass
    except Exception as e:
        print(f"尝试点击排序按钮时出错: {e}")
    
    # 先截图保存当前页面，帮助调试
    driver.save_screenshot("flight_page.png")
    print(f"页面截图已保存为 flight_page.png")
    
    # 打印页面标题和URL，确认我们在正确的页面上
    print(f"当前页面标题: {driver.title}")
    print(f"当前URL: {driver.current_url}")
    
    # 尝试多种可能的选择器，从通用到特定
    possible_container_selectors = [
        ".m-airfly-lst",             # 去哪儿网常见的航班列表容器
        ".m-airfly-lst.assist-igrone-tbindex",  # 尝试匹配包含航班列表的主要容器
        ".flight-lists-container", 
        ".flight-list", 
        ".list-container",
        ".flight-result",
        ".avt-column",               # 新版本的去哪儿网可能使用这个类
        "#list_box",                 # 去哪儿网的列表容器ID
        ".flight_list_box",          # 其他可能的列表容器
        "div[class*='flight']",      # 包含'flight'的div
        "div[class*='list']",        # 包含'list'的div
        "div[id*='list']"            # ID包含'list'的div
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
        ".b-airfly",                  # 去哪儿网航班项常见类名
        ".flight-item", 
        ".avt-column",                # 新版本去哪儿网使用的类
        ".list-item",
        ".flight-box",                # 其他可能的航班项容器
        ".J_item",                    # 去哪儿网可能使用的项目标识类
        ".aircardbox",                # 移动版可能使用的类
        ".plane-box",                 # 另一个可能的航班容器
        ".list-card",                 # 卡片式列表项
        "div[class*='flight-item']",
        "div[class*='flight']",
        ".flight-list-item",
        "li[class*='flight']",
        "div[data-v-][data-id]",      # 带有data-v属性和data-id的元素
        "div[data-v]",                # 任何带有data-v属性的元素 
        "[data-track*='flight']",     # 带有飞行相关数据跟踪属性的元素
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

    # 如果没有找到航班项，尝试使用更多方法
    if not flight_items:
        print("标准方法未找到航班项，尝试替代方案...")
        
        # 先保存页面源码以便分析
        with open("page_source.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        print("页面源代码已保存到 page_source.html")
        
        # 尝试一次最后的查找尝试 - 查找任何包含价格信息的元素
        try:
            print("尝试定位任何包含价格信息的元素...")
            price_elements = driver.find_elements(By.XPATH, "//*[contains(text(), '¥') or contains(text(), '元')]")
            if price_elements:
                print(f"找到了 {len(price_elements)} 个可能包含价格的元素")
                
                # 尝试从这些价格元素向上查找可能的航班项容器
                for i, elem in enumerate(price_elements[:5]):  # 只检查前5个
                    print(f"潜在价格元素 {i+1}: {elem.text}")
                    
                    # 尝试找到这个价格元素的父容器，可能是航班项
                    try:
                        # 向上查找最多5层父元素
                        parent = elem
                        for _ in range(5):
                            parent = driver.execute_script("return arguments[0].parentElement", parent)
                            if parent:
                                # 检查这个父元素是否包含典型的航班信息
                                parent_text = parent.text
                                if re.search(r'\d{1,2}:\d{2}', parent_text) and len(parent_text) > 50:
                                    print(f"找到可能的航班项容器: {parent_text[:100]}...")
                                    flight_items.append(parent)
                                    # 只添加5个这样的项目以避免重复
                                    if len(flight_items) >= 5:
                                        break
                            else:
                                break
                    except Exception as parent_err:
                        print(f"尝试查找父容器时出错: {parent_err}")
                        continue
                
                if flight_items:
                    print(f"通过价格元素找到了 {len(flight_items)} 个可能的航班项")
            else:
                print("未找到任何价格元素")
                
            # 如果仍然没有找到航班项，尝试使用其他方式
            if not flight_items:
                print("尝试从整个页面提取航班信息...")
                
                # 尝试查找包含典型航班时间格式的元素
                time_elements = driver.find_elements(By.XPATH, "//*[text()[contains(., ':')]]")
                if time_elements:
                    print(f"找到 {len(time_elements)} 个可能包含时间的元素")
                    
                    for time_elem in time_elements[:10]:  # 只检查前10个
                        time_text = time_elem.text
                        # 如果文本匹配时间格式(HH:MM)
                        if re.match(r'\d{1,2}:\d{2}', time_text):
                            print(f"找到可能的时间元素: {time_text}")
                            
                            # 类似上面，尝试查找父容器
                            try:
                                parent = time_elem
                                for _ in range(5):
                                    parent = driver.execute_script("return arguments[0].parentElement", parent)
                                    if parent:
                                        parent_text = parent.text
                                        if '¥' in parent_text or '元' in parent_text:
                                            print(f"找到包含时间和价格的容器: {parent_text[:100]}...")
                                            if parent not in flight_items:  # 避免重复添加
                                                flight_items.append(parent)
                                    else:
                                        break
                            except Exception as time_err:
                                print(f"从时间元素查找航班项时出错: {time_err}")
        except Exception as e:
            print(f"尝试替代方法查找航班信息时出错: {e}")
    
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
            # 先尝试标准选择器
            for selector in ['p.flight-item-name', '.airline-name', '.carrier-name', '.flight-name', 
                             'div[class*="airline"]', 'span[class*="carrier"]']:
                try:
                    airline_element = flight_item.find_element(By.CSS_SELECTOR, selector)
                    if airline_element and airline_element.text.strip():
                        airline_name = airline_element.text.strip()
                        print(f"找到航空公司: {airline_name}，使用选择器: {selector}")
                        break
                except NoSuchElementException:
                    continue
                    
            # 如果没找到，尝试找带有data-reactid属性的span元素
            if airline_name == "未知航空公司":
                try:
                    spans = flight_item.find_elements(By.XPATH, ".//span[contains(@data-reactid, '.1.4.0.2.2.0')]")
                    for span in spans:
                        if span.text.strip():
                            airline_name = span.text.strip()
                            print(f"通过data-reactid属性找到航空公司: {airline_name}")
                            break
                except Exception as e:
                    print(f"查找航空公司元素时出错: {e}")
            
            # 尝试多种可能的选择器提取起飞时间
            departure_time = "未知时间"
            # 先尝试标准选择器
            for selector in ['.depart-time strong', '.departure-time', '.time-depart', 
                            'div[class*="time"] strong', '*[class*="depart"] strong', 
                            '.time', 'strong', '*[class*="time"]', 'h2']:
                try:
                    time_element = flight_item.find_element(By.CSS_SELECTOR, selector)
                    if time_element and time_element.text.strip():
                        departure_time = time_element.text.strip()
                        print(f"找到起飞时间: {departure_time}，使用选择器: {selector}")
                        break
                except NoSuchElementException:
                    continue

            # 如果没找到，尝试找特定的data-reactid属性
            if departure_time == "未知时间":
                try:
                    # 查找包含时间信息的h2元素
                    time_elements = flight_item.find_elements(By.XPATH, ".//h2[contains(@data-reactid, '.1.4.0.2.2.0')]")
                    for elem in time_elements:
                        if elem.text.strip() and re.match(r'\d{1,2}:\d{2}', elem.text.strip()):
                            departure_time = elem.text.strip()
                            print(f"通过data-reactid属性找到起飞时间: {departure_time}")
                            break
                except Exception as e:
                    print(f"查找时间元素时出错: {e}")
                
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
                "Route": f"{origin_city_code}-{dest_city_code}"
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
    excel_filename = f"qunar_flight_prices.xlsx"
    
    # 保存到Excel文件
    try:
        df.to_excel(excel_filename, index=False, engine='openpyxl')
        print(f"数据已成功保存到 {excel_filename}")
        print(f"\n共抓取到 {len(all_flights_data)} 条航班信息。")
        print(df.to_string(index=False))  # 在控制台打印数据
    except Exception as e:
        print(f"保存Excel文件时出错: {e}")
else:
    print("未提取到任何航班数据，尝试API方式...")
    try:
        print("尝试访问去哪儿网移动端API...")
        api_url = f"https://m.flight.qunar.com/flight/api/v1/domestic/search?_firstScreen=true&depCity=BJS&arrCity=SZX&goDate={flight_date}&searchType=OneWay"
        
        # 使用请求头模拟移动设备访问
        api_headers = {
            "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1",
            "Referer": "https://m.flight.qunar.com/",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Origin": "https://m.flight.qunar.com"
        }
        
        # 发送API请求
        api_response = requests.get(api_url, headers=api_headers)
        
        if api_response.status_code == 200:
            api_data = api_response.json()
            print("成功从移动端API获取响应")
            
            # 检查返回的数据结构
            if 'data' in api_data and 'flightList' in api_data.get('data', {}):
                flight_list = api_data['data']['flightList']
                print(f"API返回了 {len(flight_list)} 条航班数据")
                
                # 解析每个航班
                for flight in flight_list:
                    flight_info = {
                        "Airline": flight.get('airlineName', '未知'),
                        "Departure_Time": flight.get('depTime', '未知'),
                        "Price": f"¥{flight.get('price', {}).get('price', '未知')}",
                        "Date": flight_date,
                        "Route":f"{data.get('origin_city_code')}-{data.get('dest_city_code')}"
                    }
                    all_flights_data.append(flight_info)
                    print(f"从API解析到航班: {flight_info}")
                
                # 如果从API获取到了数据，保存到Excel
                if all_flights_data:
                    df = pd.DataFrame(all_flights_data)
                    excel_filename = f"qunar-flight_prices_API_{origin_city_code}_{dest_city_code}_{flight_date}.xlsx"
                    df.to_excel(excel_filename, index=False, engine='openpyxl')
                    print(f"数据已从API成功保存到 {excel_filename}")
                    print(f"\n共从API获取 {len(all_flights_data)} 条航班信息。")
                    print(df.to_string(index=False))
            else:
                print("API返回的数据结构不符合预期，无法提取航班信息")
        else:
            print(f"API请求失败，状态码: {api_response.status_code}")
            
    except Exception as api_err:
        print(f"尝试API方式时出错: {api_err}")
        
    # 如果仍然没有数据，给出提示
    if not all_flights_data:
        print("\n所有尝试都未能获取到航班数据，可能原因：")
        print("1. 网站改版或更新了反爬虫机制")
        print("2. 选定日期确实没有航班（但您手动搜索时看到了航班，说明可能是爬虫问题）")
        print("3. 需要登录或处理CAPTCHA验证")
        print("\n建议:")
        print("- 使用手动设置的Cookie来模拟已登录状态")
        print("- 使用代理IP绕过可能的IP限制")
        print("- 分析网站的API请求，尝试直接调用API")
        print("- 考虑使用付费数据服务获取航班信息")