import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkcalendar import DateEntry
import pandas as pd
import threading
import subprocess
import sys
import os
from datetime import datetime, timedelta
import json
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class FlightCrawlerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("智能航班查询系统 - Flight Crawler Pro")
        self.root.geometry("1200x800")
        self.root.configure(bg='#f0f0f0')
        
        # 设置主题样式
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # 配置样式
        self.configure_styles()
        
        # 存储查询结果
        self.current_results = []
        self.query_history = []
        
        # 创建主界面
        self.create_main_interface()
        
        # 加载查询历史
        self.load_query_history()
        
    def configure_styles(self):
        """配置界面样式"""
        # 配置按钮样式
        self.style.configure('Accent.TButton',
                           background='#4CAF50',
                           foreground='white',
                           font=('Microsoft YaHei', 10, 'bold'),
                           padding=(10, 5))
        
        self.style.configure('Secondary.TButton',
                           background='#2196F3',
                           foreground='white',
                           font=('Microsoft YaHei', 9),
                           padding=(8, 4))
        
        self.style.configure('Warning.TButton',
                           background='#FF9800',
                           foreground='white',
                           font=('Microsoft YaHei', 9),
                           padding=(8, 4))
        
        # 配置标签样式
        self.style.configure('Title.TLabel',
                           font=('Microsoft YaHei', 16, 'bold'),
                           background='#f0f0f0',
                           foreground='#333333')
        
        self.style.configure('Subtitle.TLabel',
                           font=('Microsoft YaHei', 12, 'bold'),
                           background='#f0f0f0',
                           foreground='#555555')
        
        self.style.configure('Info.TLabel',
                           font=('Microsoft YaHei', 9),
                           background='#f0f0f0',
                           foreground='#666666')
        
    def create_main_interface(self):
        """创建主界面"""
        # 创建主容器
        main_container = ttk.Frame(self.root)
        main_container.pack(fill='both', expand=True, padx=10, pady=10)
        
        # 创建左侧面板（查询区域）
        left_frame = ttk.LabelFrame(main_container, text="航班查询", padding=15)
        left_frame.pack(side='left', fill='both', expand=False, padx=(0, 10))
        
        # 创建右侧面板（结果和图表区域）
        right_frame = ttk.Frame(main_container)
        right_frame.pack(side='right', fill='both', expand=True)
        
        # 创建左侧查询界面
        self.create_query_panel(left_frame)
        
        # 创建右侧结果界面
        self.create_results_panel(right_frame)
        
    def create_query_panel(self, parent):
        """创建查询面板"""
        # 标题
        title_label = ttk.Label(parent, text="✈️ 智能航班搜索", style='Title.TLabel')
        title_label.pack(pady=(0, 20))
        
        # 出发城市
        ttk.Label(parent, text="出发城市:", font=('Microsoft YaHei', 10)).pack(anchor='w', pady=(10, 5))
        self.origin_var = tk.StringVar(value="北京")
        origin_frame = ttk.Frame(parent)
        origin_frame.pack(fill='x', pady=(0, 10))
        
        self.origin_entry = ttk.Combobox(origin_frame, textvariable=self.origin_var, 
                                        values=self.get_city_list(), width=15)
        self.origin_entry.pack(side='left', fill='x', expand=True)
        
        # 到达城市
        ttk.Label(parent, text="到达城市:", font=('Microsoft YaHei', 10)).pack(anchor='w', pady=(10, 5))
        self.dest_var = tk.StringVar(value="深圳")
        dest_frame = ttk.Frame(parent)
        dest_frame.pack(fill='x', pady=(0, 10))
        
        self.dest_entry = ttk.Combobox(dest_frame, textvariable=self.dest_var,
                                      values=self.get_city_list(), width=15)
        self.dest_entry.pack(side='left', fill='x', expand=True)
        
        # 交换按钮
        swap_btn = ttk.Button(parent, text="🔄 交换", command=self.swap_cities, style='Secondary.TButton')
        swap_btn.pack(pady=5)
        
        # 出发日期
        ttk.Label(parent, text="出发日期:", font=('Microsoft YaHei', 10)).pack(anchor='w', pady=(10, 5))
        self.date_var = tk.StringVar()
        self.date_entry = DateEntry(parent, textvariable=self.date_var, date_pattern='yyyy-mm-dd',
                                   mindate=datetime.now(), width=18, font=('Microsoft YaHei', 10))
        self.date_entry.pack(fill='x', pady=(0, 10))
        self.date_entry.set_date(datetime.now() + timedelta(days=1))
        
        # 爬虫选择
        ttk.Label(parent, text="选择爬虫:", font=('Microsoft YaHei', 10)).pack(anchor='w', pady=(10, 5))
        
        # 使用字典来存储每个爬虫的选择状态
        self.crawler_vars = {
            "去哪儿网": tk.BooleanVar(value=True),
            "携程网": tk.BooleanVar(value=False),
            "同程网": tk.BooleanVar(value=False),
            "飞猪网": tk.BooleanVar(value=False)
        }
        
        crawler_frame = ttk.Frame(parent)
        crawler_frame.pack(fill='x', pady=(0, 15))
        
        crawlers = list(self.crawler_vars.keys())
        for i, crawler in enumerate(crawlers):
            row = i // 2
            col = i % 2
            ttk.Checkbutton(crawler_frame, text=crawler, variable=self.crawler_vars[crawler]).grid(
            row=row, column=col, sticky='w', padx=5, pady=2)
        
        # 全选按钮
        def toggle_all():
            new_state = self.select_all_var.get()
            for var in self.crawler_vars.values():
                var.set(new_state)
        
        self.select_all_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(crawler_frame, text="全选", variable=self.select_all_var, 
                   command=toggle_all).grid(row=(len(crawlers)+1)//2, column=0, sticky='w', padx=5, pady=2)
        
        # 高级选项
        advanced_frame = ttk.LabelFrame(parent, text="高级选项", padding=10)
        advanced_frame.pack(fill='x', pady=(0, 15))
        
        # 价格范围
        ttk.Label(advanced_frame, text="价格范围:", font=('Microsoft YaHei', 9)).pack(anchor='w')
        price_frame = ttk.Frame(advanced_frame)
        price_frame.pack(fill='x', pady=5)
        
        self.min_price = tk.StringVar(value="0")
        self.max_price = tk.StringVar(value="10000")
        ttk.Entry(price_frame, textvariable=self.min_price, width=8).pack(side='left')
        ttk.Label(price_frame, text=" - ").pack(side='left')
        ttk.Entry(price_frame, textvariable=self.max_price, width=8).pack(side='left')
        ttk.Label(price_frame, text=" 元").pack(side='left')
        
        # 时间范围
        ttk.Label(advanced_frame, text="起飞时间:", font=('Microsoft YaHei', 9)).pack(anchor='w', pady=(10, 0))
        time_frame = ttk.Frame(advanced_frame)
        time_frame.pack(fill='x', pady=5)
        
        self.time_range = tk.StringVar(value="全天")
        time_options = ["全天", "早班(06:00-12:00)", "午班(12:00-18:00)", "晚班(18:00-24:00)"]
        ttk.Combobox(time_frame, textvariable=self.time_range, values=time_options, 
                    state='readonly', width=20).pack()
        
        # 操作按钮
        button_frame = ttk.Frame(parent)
        button_frame.pack(fill='x', pady=15)
        
        # 搜索按钮
        self.search_btn = ttk.Button(button_frame, text="🔍 开始搜索", 
                                    command=self.start_search, style='Accent.TButton')
        self.search_btn.pack(fill='x', pady=2)
        
        # 停止按钮
        self.stop_btn = ttk.Button(button_frame, text="⏹️ 停止搜索", 
                                  command=self.stop_search, style='Warning.TButton', state='disabled')
        self.stop_btn.pack(fill='x', pady=2)
        
        # 清空结果按钮
        ttk.Button(button_frame, text="🗑️ 清空结果", 
                  command=self.clear_results, style='Secondary.TButton').pack(fill='x', pady=2)
        
        # 导出数据按钮
        ttk.Button(button_frame, text="📊 导出数据", 
                  command=self.export_data, style='Secondary.TButton').pack(fill='x', pady=2)
        
        # 查看历史按钮
        ttk.Button(button_frame, text="📜 查询历史", 
                  command=self.show_history, style='Secondary.TButton').pack(fill='x', pady=2)
        
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(parent, variable=self.progress_var, mode='indeterminate')
        self.progress_bar.pack(fill='x', pady=(10, 0))
        
        # 状态标签
        self.status_label = ttk.Label(parent, text="准备就绪", style='Info.TLabel')
        self.status_label.pack(pady=5)
        
    def create_results_panel(self, parent):
        """创建结果面板"""
        # 创建Notebook组件用于标签页
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill='both', expand=True)
        
        # 结果列表标签页
        self.create_results_tab()
        
        # 价格图表标签页
        self.create_chart_tab()
        
        # 统计信息标签页
        self.create_stats_tab()
        
    def create_results_tab(self):
        """创建结果列表标签页"""
        results_frame = ttk.Frame(self.notebook)
        self.notebook.add(results_frame, text="✈️ 航班列表")
        
        # 工具栏
        toolbar = ttk.Frame(results_frame)
        toolbar.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(toolbar, text="排序方式:", font=('Microsoft YaHei', 9)).pack(side='left', padx=5)
        self.sort_var = tk.StringVar(value="价格")
        sort_combo = ttk.Combobox(toolbar, textvariable=self.sort_var, 
                                 values=["价格", "时间", "航空公司"], width=10, state='readonly')
        sort_combo.pack(side='left', padx=5)
        sort_combo.bind('<<ComboboxSelected>>', self.sort_results)
        
        ttk.Button(toolbar, text="🔄 刷新", command=self.refresh_results).pack(side='left', padx=5)
        
        # 搜索框
        ttk.Label(toolbar, text="筛选:", font=('Microsoft YaHei', 9)).pack(side='left', padx=(20, 5))
        self.filter_var = tk.StringVar()
        filter_entry = ttk.Entry(toolbar, textvariable=self.filter_var, width=15)
        filter_entry.pack(side='left', padx=5)
        filter_entry.bind('<KeyRelease>', self.filter_results)
        
        # 结果数量标签
        self.result_count_label = ttk.Label(toolbar, text="结果: 0 条", font=('Microsoft YaHei', 9))
        self.result_count_label.pack(side='right', padx=5)
        
        # 创建Treeview
        tree_frame = ttk.Frame(results_frame)
        tree_frame.pack(fill='both', expand=True, padx=5, pady=5)
        
        # 定义列
        columns = ('航空公司', '出发时间', '价格', '日期', '航线', '来源')
        self.results_tree = ttk.Treeview(tree_frame, columns=columns, show='headings', height=15)
        
        # 设置列标题和宽度
        column_widths = {'航空公司': 150, '出发时间': 100, '价格': 100, '日期': 100, '航线': 150, '来源': 100}
        for col in columns:
            self.results_tree.heading(col, text=col, command=lambda c=col: self.sort_by_column(c))
            self.results_tree.column(col, width=column_widths.get(col, 100))
        
        # 添加滚动条
        v_scrollbar = ttk.Scrollbar(tree_frame, orient='vertical', command=self.results_tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient='horizontal', command=self.results_tree.xview)
        self.results_tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # 布局
        self.results_tree.grid(row=0, column=0, sticky='nsew')
        v_scrollbar.grid(row=0, column=1, sticky='ns')
        h_scrollbar.grid(row=1, column=0, sticky='ew')
        
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
        # 绑定双击事件
        self.results_tree.bind('<Double-1>', self.on_result_double_click)
        
    def create_chart_tab(self):
        """创建价格图表标签页"""
        chart_frame = ttk.Frame(self.notebook)
        self.notebook.add(chart_frame, text="📊 价格图表")
        
        # 图表工具栏
        chart_toolbar = ttk.Frame(chart_frame)
        chart_toolbar.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(chart_toolbar, text="图表类型:", font=('Microsoft YaHei', 9)).pack(side='left', padx=5)
        self.chart_type_var = tk.StringVar(value="柱状图")
        chart_combo = ttk.Combobox(chart_toolbar, textvariable=self.chart_type_var,
                                  values=["柱状图", "来源对比图", "折线图", "散点图", "箱线图"], width=12, state='readonly')
        chart_combo.pack(side='left', padx=5)
        chart_combo.bind('<<ComboboxSelected>>', self.update_chart)
        
        ttk.Button(chart_toolbar, text="📊 更新图表", command=self.update_chart).pack(side='left', padx=5)
        ttk.Button(chart_toolbar, text="💾 保存图表", command=self.save_chart).pack(side='left', padx=5)
        
        # 创建matplotlib图表
        self.create_matplotlib_chart(chart_frame)
        
    def create_stats_tab(self):
        """创建统计信息标签页"""
        stats_frame = ttk.Frame(self.notebook)
        self.notebook.add(stats_frame, text="📈 统计信息")
        
        # 创建统计信息显示区域
        stats_container = ttk.Frame(stats_frame)
        stats_container.pack(fill='both', expand=True, padx=10, pady=10)
        
        # 左侧统计信息
        left_stats = ttk.LabelFrame(stats_container, text="基本统计", padding=10)
        left_stats.pack(side='left', fill='both', expand=True, padx=(0, 5))
        
        self.stats_text = tk.Text(left_stats, height=20, width=40, font=('Microsoft YaHei', 10))
        self.stats_text.pack(fill='both', expand=True)
        
        # 右侧价格分布
        right_stats = ttk.LabelFrame(stats_container, text="价格分析", padding=10)
        right_stats.pack(side='right', fill='both', expand=True, padx=(5, 0))
        
        self.price_analysis_text = tk.Text(right_stats, height=20, width=40, font=('Microsoft YaHei', 10))
        self.price_analysis_text.pack(fill='both', expand=True)
        
    def create_matplotlib_chart(self, parent):
        """创建matplotlib图表"""
        # 设置中文字体
        plt.rcParams['font.sans-serif'] = ['Microsoft YaHei']
        plt.rcParams['axes.unicode_minus'] = False
        
        # 创建图表
        self.fig, self.ax = plt.subplots(figsize=(10, 6))
        self.ax.set_title('航班价格分析')
        
        # 嵌入tkinter
        self.canvas = FigureCanvasTkAgg(self.fig, parent)
        self.canvas.get_tk_widget().pack(fill='both', expand=True, padx=5, pady=5)
        
    def get_city_list(self):
        """获取城市列表"""
        return [
            "北京", "上海", "广州", "深圳", "杭州", "南京", "成都", "重庆",
            "西安", "武汉", "天津", "青岛", "大连", "厦门", "昆明", "贵阳",
            "长沙", "郑州", "济南", "福州", "南昌", "合肥", "石家庄", "太原",
            "呼和浩特", "沈阳", "长春", "哈尔滨", "南宁", "海口", "三亚", "拉萨",
            "银川", "西宁", "乌鲁木齐", "兰州"
        ]
    
    def swap_cities(self):
        """交换出发和到达城市"""
        origin = self.origin_var.get()
        dest = self.dest_var.get()
        self.origin_var.set(dest)
        self.dest_var.set(origin)
        
    def start_search(self):
        """开始搜索"""
        # 验证输入
        if not self.validate_input():
            return
            
        # 更新界面状态
        self.search_btn.config(state='disabled')
        self.stop_btn.config(state='normal')
        self.progress_bar.start()
        self.status_label.config(text="正在搜索中...")
        
        # 在新线程中执行搜索
        self.search_thread = threading.Thread(target=self.perform_search)
        self.search_thread.daemon = True
        self.search_thread.start()
        
    def validate_input(self):
        """验证用户输入"""
        if not self.origin_var.get().strip():
            messagebox.showerror("错误", "请输入出发城市")
            return False
            
        if not self.dest_var.get().strip():
            messagebox.showerror("错误", "请输入到达城市")
            return False
            
        if self.origin_var.get() == self.dest_var.get():
            messagebox.showerror("错误", "出发城市和到达城市不能相同")
            return False
            
        try:
            selected_date = datetime.strptime(self.date_var.get(), '%Y-%m-%d')
            if selected_date < datetime.now():
                messagebox.showerror("错误", "出发日期不能是过去的日期")
                return False
        except ValueError:
            messagebox.showerror("错误", "日期格式不正确")
            return False
            
        return True
        
    def perform_search(self):
        """执行搜索操作"""
        try:
            # 获取参数
            origin = self.origin_var.get()
            dest = self.dest_var.get()
            date = self.date_var.get()
            
            # 获取选中的爬虫
            selected_crawlers = []
            for crawler_name, var in self.crawler_vars.items():
                if var.get():
                    selected_crawlers.append(crawler_name)
            
            if not selected_crawlers:
                self.root.after(0, lambda: messagebox.showwarning("提示", "请至少选择一个爬虫"))
                return
            
            # 保存查询历史
            self.save_query_to_history(origin, dest, date, ", ".join(selected_crawlers))
            # 创建配置文件（推荐方式）
            config_path = self.create_config_file(origin, dest, date)
            
            # 根据选择的爬虫执行相应的脚本
            if self.crawler_vars["去哪儿网"].get():
                self.run_crawler_with_config("qunar-crawler.py", config_path, "去哪儿网")
            
            if self.crawler_vars["携程网"].get():
                self.run_crawler_with_config("xiecheng-crawler.py", config_path, "携程网")
                
            if self.crawler_vars["同程网"].get():
                self.run_crawler_with_config("tongcheng-crawler.py", config_path, "同程网")
                
            if self.crawler_vars["飞猪网"].get():
                self.run_crawler_with_config("feizhu-crawler.py", config_path, "飞猪网")
            
            # 加载结果
            self.load_search_results(origin, dest, date)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("错误", f"搜索过程中发生错误：{str(e)}"))
        finally:
            # 更新界面状态
            self.root.after(0, self.search_completed)
            
    def run_crawler(self, script_name, origin, dest, date):
        """运行指定的爬虫脚本"""
        script_path = os.path.join(os.path.dirname(__file__), script_name)
        if os.path.exists(script_path):
            # 更新状态
            self.root.after(0, lambda: self.status_label.config(text=f"正在运行 {script_name}..."))
            
            # 修改脚本中的参数并运行
            self.modify_and_run_script(script_path, origin, dest, date)
        else:
            print(f"脚本文件不存在: {script_path}")
            
    def run_crawler_with_args(self, script_name, origin, dest, date):
        """使用命令行参数运行爬虫"""
        script_path = os.path.join(os.path.dirname(__file__), script_name)
        if os.path.exists(script_path):
            # 更新状态
            self.root.after(0, lambda: self.status_label.config(text=f"正在运行 {script_name}..."))
            
            try:
                # 使用命令行参数传递数据
                result = subprocess.run([
                    sys.executable, script_path,
                    '--origin', origin,
                    '--dest', dest,
                    '--date', date
                ], capture_output=True, text=True, timeout=300)
                
                if result.returncode != 0:
                    print(f"脚本执行失败: {result.stderr}")
            except subprocess.TimeoutExpired:
                print(f"脚本执行超时: {script_path}")
            except Exception as e:
                print(f"执行脚本时出错: {e}")
        else:
            print(f"脚本文件不存在: {script_path}")
    
    def create_config_file(self, origin, dest, date):
        """创建配置文件传递参数"""
        config = {
            'origin_city_code': origin,
            'dest_city_code': dest,
            'flight_date': date,
            'timestamp': datetime.now().isoformat()
        }
        
        config_path = 'crawler_config.json'
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            return config_path
        except Exception as e:
            print(f"创建配置文件失败: {e}")
            return None
    
    def run_crawler_with_config(self, script_name, config_path, source_name):
        """使用配置文件运行爬虫"""
        script_path = os.path.join(os.path.dirname(__file__), script_name)
        if os.path.exists(script_path):
            # 更新状态
            self.root.after(0, lambda: self.status_label.config(text=f"正在运行 {source_name}..."))
            
            try:
                # 使用配置文件作为参数运行脚本
                result = subprocess.run([sys.executable, script_path], 
                                      capture_output=True, text=True, timeout=300, cwd=os.path.dirname(__file__))
                
                if result.returncode != 0:
                    print(f"{source_name} 脚本执行失败: {result.stderr}")
                else:
                    print(f"{source_name} 脚本执行成功")
            except subprocess.TimeoutExpired:
                print(f"{source_name} 脚本执行超时: {script_path}")
            except Exception as e:
                print(f"执行 {source_name} 脚本时出错: {e}")
        else:
            print(f"脚本文件不存在: {script_path}")
    
    def modify_and_run_script(self, script_path, origin, dest, date):
        """修改脚本参数并运行"""
        try:
            # 读取脚本内容
            with open(script_path, 'r', encoding='utf-8') as f:
                script_content = f.read()
            
            # 修改参数
            script_content = script_content.replace(
                'origin_city_code = "北京"',
                f'origin_city_code = "{origin}"'
            )
            script_content = script_content.replace(
                'dest_city_code = "深圳"',
                f'dest_city_code = "{dest}"'
            )
            script_content = script_content.replace(
                'flight_date = "2025-09-05"',
                f'flight_date = "{date}"'
            )
            
            # 创建临时脚本文件
            temp_script = script_path.replace('.py', '_temp.py')
            with open(temp_script, 'w', encoding='utf-8') as f:
                f.write(script_content)
            
            # 运行脚本
            result = subprocess.run([sys.executable, temp_script], 
                                  capture_output=True, text=True, timeout=300)
            
            # 清理临时文件
            if os.path.exists(temp_script):
                os.remove(temp_script)
                
            if result.returncode != 0:
                print(f"脚本执行失败: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            print(f"脚本执行超时: {script_path}")
        except Exception as e:
            print(f"执行脚本时出错: {e}")
            
    def load_search_results(self, origin, dest, date):
        """加载搜索结果"""
        self.current_results = []
        total_loaded = 0
        
        # 定义爬虫文件映射
        crawler_files = {
            "qunar_flight_prices.xlsx": "去哪儿网",
            "xiecheng_flight_prices.xlsx": "携程网", 
            "tongcheng_flight_prices.xlsx": "同程网",
            "feizhu_flight_prices.xlsx": "飞猪网"
        }
        
        # 查找结果文件
        for filename, source_name in crawler_files.items():
            if os.path.exists(filename):
                try:
                    df = pd.read_excel(filename)
                    rows_count = len(df)
                    total_loaded += rows_count
                    for _, row in df.iterrows():
                        self.current_results.append({
                            'airline': row.get('Airline', '未知'),
                            'departure_time': row.get('Departure_Time', '未知'),
                            'price': row.get('Price', '未知'),
                            'date': row.get('Date', date),
                            'route': row.get('Route', f"{origin}-{dest}"),
                            'source': source_name,
                            'flight_no': row.get('Flight_No', '')  # 可选的航班号字段
                        })
                    print(f"从 {filename} 加载了 {rows_count} 条数据")
                except Exception as e:
                    print(f"读取文件 {filename} 时出错: {e}")
        
        print(f"总共加载了 {total_loaded} 条原始数据，当前处理了 {len(self.current_results)} 条")
        
        # 记录过滤前的数量
        before_filter = len(self.current_results)
        
        # 过滤结果
        self.filter_by_price_and_time()
        
        # 记录过滤后的数量
        after_filter = len(self.current_results)
        print(f"价格和时间筛选: {before_filter} -> {after_filter} 条 (减少了 {before_filter - after_filter} 条)")
        
        # 更新界面
        self.root.after(0, self.update_results_display)
        
    def filter_by_price_and_time(self):
        """根据价格和时间过滤结果"""
        filtered_results = []
        failed_prices = 0
        
        try:
            min_price = float(self.min_price.get())
            max_price = float(self.max_price.get())
        except ValueError:
            min_price, max_price = 0, 999999
            
        time_range = self.time_range.get()
        
        for result in self.current_results:
            # 价格过滤 - 增强版解析
            price_str = result['price']
            if isinstance(price_str, str):
                # 移除所有可能的特殊字符
                import re
                # 保留数字、小数点和逗号（用于千位分隔）
                price_str = re.sub(r'[^\d.,]', '', price_str)
                # 将逗号替换为空（处理千位分隔符）
                price_str = price_str.replace(',', '')
                
                if price_str:
                    try:
                        price = float(price_str)
                        if not (min_price <= price <= max_price):
                            continue
                    except ValueError:
                        print(f"无法解析价格: {result['price']} -> {price_str}")
                        failed_prices += 1
                        # 不过滤掉，让它显示出来，价格筛选会失效
                        # continue
                else:
                    print(f"空价格字符串: {result['price']}")
                    failed_prices += 1
                    # 不过滤掉，让它显示出来
                    # continue
            
            # 时间过滤
            if time_range != "全天":
                departure_time = result['departure_time']
                if not self.time_in_range(departure_time, time_range):
                    continue
                    
            filtered_results.append(result)
            
        self.current_results = filtered_results
        
    def time_in_range(self, time_str, time_range):
        """检查时间是否在指定范围内"""
        try:
            time_obj = datetime.strptime(time_str, '%H:%M').time()
            hour = time_obj.hour
            
            if time_range == "早班(06:00-12:00)":
                return 6 <= hour < 12
            elif time_range == "午班(12:00-18:00)":
                return 12 <= hour < 18
            elif time_range == "晚班(18:00-24:00)":
                return 18 <= hour <= 23
                
        except ValueError:
            pass
            
        return True
        
    def update_results_display(self):
        """更新结果显示"""
        # 清空现有结果
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
            
        # 添加新结果
        for result in self.current_results:
            self.results_tree.insert('', 'end', values=(
                result['airline'],
                result['departure_time'],
                result['price'],
                result['date'],
                result['route'],
                result['source']
            ))
            
        # 更新结果数量
        self.result_count_label.config(text=f"结果: {len(self.current_results)} 条")
        
        # 更新图表和统计
        self.update_chart()
        self.update_statistics()
        
    def search_completed(self):
        """搜索完成后的界面更新"""
        self.search_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.progress_bar.stop()
        
        if self.current_results:
            self.status_label.config(text=f"搜索完成，找到 {len(self.current_results)} 条结果")
            messagebox.showinfo("完成", f"搜索完成！\n找到 {len(self.current_results)} 条航班信息")
        else:
            self.status_label.config(text="搜索完成，未找到结果")
            messagebox.showwarning("提示", "未找到符合条件的航班信息")
            
    def stop_search(self):
        """停止搜索"""
        # 这里可以添加停止搜索的逻辑
        self.search_btn.config(state='normal')
        self.stop_btn.config(state='disabled')
        self.progress_bar.stop()
        self.status_label.config(text="搜索已停止")
        
    def clear_results(self):
        """清空结果"""
        self.current_results = []
        self.update_results_display()
        self.status_label.config(text="结果已清空")
        
    def export_data(self):
        """导出数据"""
        if not self.current_results:
            messagebox.showwarning("提示", "没有数据可以导出")
            return
            
        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel文件", "*.xlsx"), ("CSV文件", "*.csv"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                df = pd.DataFrame(self.current_results)
                if file_path.endswith('.xlsx'):
                    df.to_excel(file_path, index=False)
                else:
                    df.to_csv(file_path, index=False, encoding='utf-8-sig')
                messagebox.showinfo("成功", f"数据已导出到：{file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"导出失败：{str(e)}")
                
    def save_query_to_history(self, origin, dest, date, crawler):
        """保存查询历史"""
        query = {
            'datetime': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'origin': origin,
            'dest': dest,
            'date': date,
            'crawler': crawler
        }
        self.query_history.append(query)
        
        # 保存到文件
        try:
            with open('query_history.json', 'w', encoding='utf-8') as f:
                json.dump(self.query_history[-20:], f, ensure_ascii=False, indent=2)  # 只保存最近20条
        except Exception as e:
            print(f"保存查询历史失败: {e}")
            
    def load_query_history(self):
        """加载查询历史"""
        try:
            if os.path.exists('query_history.json'):
                with open('query_history.json', 'r', encoding='utf-8') as f:
                    self.query_history = json.load(f)
        except Exception as e:
            print(f"加载查询历史失败: {e}")
            self.query_history = []
            
    def show_history(self):
        """显示查询历史"""
        if not self.query_history:
            messagebox.showinfo("提示", "暂无查询历史")
            return
            
        # 创建历史窗口
        history_window = tk.Toplevel(self.root)
        history_window.title("查询历史")
        history_window.geometry("600x400")
        
        # 创建列表框
        listbox = tk.Listbox(history_window, font=('Microsoft YaHei', 10))
        listbox.pack(fill='both', expand=True, padx=10, pady=10)
        
        # 添加历史记录
        for query in reversed(self.query_history):
            item_text = f"{query['datetime']} | {query['origin']} → {query['dest']} | {query['date']} | {query['crawler']}"
            listbox.insert('end', item_text)
            
        # 双击重新搜索
        def on_history_double_click(event):
            selection = listbox.curselection()
            if selection:
                index = len(self.query_history) - 1 - selection[0]
                query = self.query_history[index]
                self.origin_var.set(query['origin'])
                self.dest_var.set(query['dest'])
                self.date_entry.set_date(datetime.strptime(query['date'], '%Y-%m-%d'))
                self.crawler_var.set(query['crawler'])
                history_window.destroy()
                
        listbox.bind('<Double-1>', on_history_double_click)
        
    def sort_results(self, event=None):
        """排序结果"""
        if not self.current_results:
            return
            
        sort_by = self.sort_var.get()
        reverse = False
        
        if sort_by == "价格":
            self.current_results.sort(key=lambda x: self.extract_price(x['price']), reverse=reverse)
        elif sort_by == "时间":
            self.current_results.sort(key=lambda x: x['departure_time'], reverse=reverse)
        elif sort_by == "航空公司":
            self.current_results.sort(key=lambda x: x['airline'], reverse=reverse)
            
        self.update_results_display()
        
    def extract_price(self, price_str):
        """从价格字符串中提取数值"""
        try:
            if isinstance(price_str, str):
                # 使用正则表达式只提取数字部分
                import re
                # 提取所有数字和小数点
                digits = re.sub(r'[^\d.,]', '', price_str)
                # 替换逗号（千位分隔符）
                digits = digits.replace(',', '')
                if digits:
                    return float(digits)
                else:
                    print(f"提取价格失败，无数字: {price_str}")
                    return 0
            elif isinstance(price_str, (int, float)):
                return float(price_str)
            else:
                print(f"未知价格类型: {type(price_str)}")
                return 0
        except Exception as e:
            print(f"价格转换出错 ({price_str}): {e}")
            return 0
            
    def filter_results(self, event=None):
        """过滤结果"""
        filter_text = self.filter_var.get().lower()
        if not filter_text:
            self.update_results_display()
            return
            
        # 清空现有显示
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
            
        # 添加符合条件的结果
        count = 0
        for result in self.current_results:
            if (filter_text in result['airline'].lower() or 
                filter_text in result['departure_time'].lower() or
                filter_text in result['price'].lower() or
                filter_text in result['source'].lower()):
                self.results_tree.insert('', 'end', values=(
                    result['airline'],
                    result['departure_time'],
                    result['price'],
                    result['date'],
                    result['route'],
                    result['source']
                ))
                count += 1
                
        self.result_count_label.config(text=f"结果: {count} 条")
        
    def sort_by_column(self, col):
        """按列排序"""
        data = [(self.results_tree.set(child, col), child) for child in self.results_tree.get_children('')]
        
        # 如果是价格列，按数值排序
        if col == '价格':
            data.sort(key=lambda x: self.extract_price(x[0]))
        else:
            data.sort()
            
        for index, (val, child) in enumerate(data):
            self.results_tree.move(child, '', index)
            
    def on_result_double_click(self, event):
        """双击结果项的处理"""
        selection = self.results_tree.selection()
        if selection:
            item = self.results_tree.item(selection[0])
            values = item['values']
            messagebox.showinfo("航班详情", 
                              f"航空公司: {values[0]}\n"
                              f"出发时间: {values[1]}\n"
                              f"价格: {values[2]}\n"
                              f"日期: {values[3]}\n"
                              f"航线: {values[4]}\n"
                              f"来源: {values[5]}")
                              
    def update_chart(self, event=None):
        """更新图表"""
        if not self.current_results:
            return
            
        self.ax.clear()
        
        # 提取数据
        airlines = [r['airline'] for r in self.current_results]
        prices = [self.extract_price(r['price']) for r in self.current_results]
        
        chart_type = self.chart_type_var.get()
        
        try:
            if chart_type == "柱状图":
                # 按航空公司统计平均价格
                airline_prices = {}
                for result in self.current_results:
                    airline = result['airline']
                    price = self.extract_price(result['price'])
                    if airline not in airline_prices:
                        airline_prices[airline] = []
                    airline_prices[airline].append(price)
                
                avg_prices = {k: sum(v)/len(v) for k, v in airline_prices.items()}
                
                airlines_list = list(avg_prices.keys())
                avg_prices_list = list(avg_prices.values())
                
                bars = self.ax.bar(airlines_list, avg_prices_list)
                self.ax.set_title('各航空公司平均价格对比')
                self.ax.set_xlabel('航空公司')
                self.ax.set_ylabel('平均价格 (元)')
                
                # 添加数值标签
                for bar, price in zip(bars, avg_prices_list):
                    height = bar.get_height()
                    self.ax.text(bar.get_x() + bar.get_width()/2., height,
                               f'¥{price:.0f}', ha='center', va='bottom')
                               
            elif chart_type == "来源对比图":
                # 按来源统计平均价格
                source_prices = {}
                for result in self.current_results:
                    source = result['source']
                    price = self.extract_price(result['price'])
                    if source not in source_prices:
                        source_prices[source] = []
                    source_prices[source].append(price)
                
                avg_prices = {k: sum(v)/len(v) for k, v in source_prices.items()}
                
                sources_list = list(avg_prices.keys())
                avg_prices_list = list(avg_prices.values())
                
                # 使用不同颜色
                colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4']
                bars = self.ax.bar(sources_list, avg_prices_list, color=colors[:len(sources_list)])
                self.ax.set_title('各平台平均价格对比')
                self.ax.set_xlabel('数据来源')
                self.ax.set_ylabel('平均价格 (元)')
                
                # 添加数值标签
                for bar, price in zip(bars, avg_prices_list):
                    height = bar.get_height()
                    self.ax.text(bar.get_x() + bar.get_width()/2., height,
                               f'¥{price:.0f}', ha='center', va='bottom')
                
            elif chart_type == "折线图":
                # 按时间排序
                time_price_data = [(r['departure_time'], self.extract_price(r['price'])) 
                                 for r in self.current_results]
                time_price_data.sort()
                
                times, prices_sorted = zip(*time_price_data) if time_price_data else ([], [])
                
                self.ax.plot(range(len(times)), prices_sorted, marker='o')
                self.ax.set_title('航班价格走势')
                self.ax.set_xlabel('航班序号')
                self.ax.set_ylabel('价格 (元)')
                
                if times:
                    # 设置x轴标签为时间
                    step = max(1, len(times) // 10)
                    self.ax.set_xticks(range(0, len(times), step))
                    self.ax.set_xticklabels([times[i] for i in range(0, len(times), step)], 
                                          rotation=45)
                
            elif chart_type == "散点图":
                # 时间 vs 价格散点图
                import matplotlib.dates as mdates
                times_numeric = range(len(prices))
                
                scatter = self.ax.scatter(times_numeric, prices, c=prices, cmap='viridis', alpha=0.6)
                self.ax.set_title('航班时间与价格分布')
                self.ax.set_xlabel('航班序号')
                self.ax.set_ylabel('价格 (元)')
                
                # 添加颜色条
                self.fig.colorbar(scatter, ax=self.ax, label='价格')
                
            elif chart_type == "箱线图":
                # 按航空公司分组的价格箱线图
                airline_groups = {}
                for r in self.current_results:
                    airline = r['airline']
                    if airline not in airline_groups:
                        airline_groups[airline] = []
                    airline_groups[airline].append(self.extract_price(r['price']))
                
                if airline_groups:
                    data_for_box = list(airline_groups.values())
                    labels = list(airline_groups.keys())
                    
                    self.ax.boxplot(data_for_box, labels=labels)
                    self.ax.set_title('各航空公司价格分布')
                    self.ax.set_xlabel('航空公司')
                    self.ax.set_ylabel('价格 (元)')
                    
            # 旋转x轴标签以避免重叠
            plt.setp(self.ax.get_xticklabels(), rotation=45, ha='right')
            
        except Exception as e:
            print(f"更新图表时出错: {e}")
            self.ax.text(0.5, 0.5, '暂无数据或数据格式错误', 
                        ha='center', va='center', transform=self.ax.transAxes)
            
        self.fig.tight_layout()
        self.canvas.draw()
        
    def save_chart(self):
        """保存图表"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG图片", "*.png"), ("JPG图片", "*.jpg"), ("PDF文件", "*.pdf")]
        )
        
        if file_path:
            try:
                self.fig.savefig(file_path, dpi=300, bbox_inches='tight')
                messagebox.showinfo("成功", f"图表已保存到：{file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"保存图表失败：{str(e)}")
                
    def update_statistics(self):
        """更新统计信息"""
        if not self.current_results:
            self.stats_text.delete(1.0, 'end')
            self.price_analysis_text.delete(1.0, 'end')
            return
            
        # 基本统计
        total_flights = len(self.current_results)
        airlines = [r['airline'] for r in self.current_results]
        prices = [self.extract_price(r['price']) for r in self.current_results if self.extract_price(r['price']) > 0]
        
        if prices:
            avg_price = sum(prices) / len(prices)
            min_price = min(prices)
            max_price = max(prices)
            
            airline_count = {}
            source_count = {}
            for result in self.current_results:
                airline = result['airline']
                source = result['source']
                airline_count[airline] = airline_count.get(airline, 0) + 1
                source_count[source] = source_count.get(source, 0) + 1
                
            most_common_airline = max(airline_count, key=airline_count.get) if airline_count else "无"
            
            stats_info = f"""航班统计信息
====================

总航班数: {total_flights}
平均价格: ¥{avg_price:.2f}
最低价格: ¥{min_price:.2f}
最高价格: ¥{max_price:.2f}
价格差: ¥{max_price - min_price:.2f}

数据来源分布:
"""
            for source, count in sorted(source_count.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / total_flights) * 100
                stats_info += f"  {source}: {count}班 ({percentage:.1f}%)\n"
                
            stats_info += f"""
航空公司数量: {len(airline_count)}
最多航班的航空公司: {most_common_airline}
(共 {airline_count.get(most_common_airline, 0)} 班)

航空公司分布:
"""
            
            for airline, count in sorted(airline_count.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / total_flights) * 100
                stats_info += f"  {airline}: {count}班 ({percentage:.1f}%)\n"
                
        else:
            stats_info = "暂无有效的价格数据"
            
        self.stats_text.delete(1.0, 'end')
        self.stats_text.insert(1.0, stats_info)
        
        # 价格分析
        if prices:
            import numpy as np
            
            # 计算价格区间分布
            price_ranges = {
                "500以下": 0,
                "500-1000": 0, 
                "1000-1500": 0,
                "1500-2000": 0,
                "2000以上": 0
            }
            
            for price in prices:
                if price < 500:
                    price_ranges["500以下"] += 1
                elif price < 1000:
                    price_ranges["500-1000"] += 1
                elif price < 1500:
                    price_ranges["1000-1500"] += 1
                elif price < 2000:
                    price_ranges["1500-2000"] += 1
                else:
                    price_ranges["2000以上"] += 1
                    
            price_analysis = f"""价格分析
====================

价格分布:
"""
            for range_name, count in price_ranges.items():
                percentage = (count / len(prices)) * 100
                price_analysis += f"  {range_name}元: {count}班 ({percentage:.1f}%)\n"
                
            # 标准差
            std_dev = np.std(prices)
            price_analysis += f"\n价格波动:\n"
            price_analysis += f"  标准差: ¥{std_dev:.2f}\n"
            
            if std_dev < 100:
                price_analysis += "  波动很小，价格相对稳定\n"
            elif std_dev < 300:
                price_analysis += "  波动适中\n"
            else:
                price_analysis += "  波动较大，价格差异明显\n"
                
            # 推荐
            price_analysis += f"\n💡 价格建议:\n"
            if min_price == max_price:
                price_analysis += "  所有航班价格相同\n"
            elif (max_price - min_price) / avg_price > 0.5:
                price_analysis += f"  价格差异较大，建议选择 ¥{min_price:.0f} 的低价航班\n"
            else:
                price_analysis += f"  价格相对稳定，可选择合适时间的航班\n"
                
        else:
            price_analysis = "暂无有效的价格数据"
            
        self.price_analysis_text.delete(1.0, 'end')
        self.price_analysis_text.insert(1.0, price_analysis)
        
    def refresh_results(self):
        """刷新结果"""
        if self.current_results:
            self.update_results_display()
            messagebox.showinfo("提示", "结果已刷新")


def main():
    root = tk.Tk()
    app = FlightCrawlerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
