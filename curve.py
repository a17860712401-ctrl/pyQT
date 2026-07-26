import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np
import matplotlib

# 使用 Tkinter 作为 Matplotlib 图形界面后端
matplotlib.use("TkAgg")

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import (
    FigureCanvasTkAgg,
    NavigationToolbar2Tk,
)


class SpectrumCompareApp(tk.Tk):
    """两条光谱曲线对比绘图工具。"""

    def __init__(self):
        super().__init__()



        self.title("光谱曲线对比工具")
        self.geometry("1200x760")
        self.minsize(900, 600)

        self.file1_path = tk.StringVar()
        self.file2_path = tk.StringVar()
        self.status_text = tk.StringVar(value="请选择两个光谱 TXT 文件。")

        self.original_xlim = None
        self.original_ylim = None

        # 鼠标拖动视图所需变量
        self.is_dragging = False

        # 鼠标按下时的屏幕像素位置
        self.drag_start_pixel_x = None
        self.drag_start_pixel_y = None

        # 鼠标按下时的坐标轴范围
        self.drag_start_xlim = None
        self.drag_start_ylim = None


        self._configure_matplotlib_font()
        self._build_interface()

    @staticmethod
    def _configure_matplotlib_font():
        """设置常见中文字体，避免坐标轴中文乱码。"""
        matplotlib.rcParams["font.sans-serif"] = [
            "Microsoft YaHei",
            "SimHei",
            "PingFang SC",
            "Heiti SC",
            "Arial Unicode MS",
            "DejaVu Sans",
        ]
        matplotlib.rcParams["axes.unicode_minus"] = False

    def _build_interface(self):
        """创建软件界面。"""
        control_frame = ttk.Frame(self, padding=10)
        control_frame.pack(side=tk.TOP, fill=tk.X)

        # 文件一
        ttk.Label(control_frame, text="光谱文件 1：").grid(
            row=0, column=0, padx=5, pady=5, sticky="e"
        )

        ttk.Entry(
            control_frame,
            textvariable=self.file1_path,
            width=90,
            state="readonly",
        ).grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        ttk.Button(
            control_frame,
            text="选择文件 1",
            command=lambda: self.select_file(1),
        ).grid(row=0, column=2, padx=5, pady=5)

        # 文件二
        ttk.Label(control_frame, text="光谱文件 2：").grid(
            row=1, column=0, padx=5, pady=5, sticky="e"
        )

        ttk.Entry(
            control_frame,
            textvariable=self.file2_path,
            width=90,
            state="readonly",
        ).grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        ttk.Button(
            control_frame,
            text="选择文件 2",
            command=lambda: self.select_file(2),
        ).grid(row=1, column=2, padx=5, pady=5)

        # 功能按钮
        button_frame = ttk.Frame(control_frame)
        button_frame.grid(
            row=2,
            column=0,
            columnspan=3,
            padx=5,
            pady=8,
        )

        ttk.Button(
            button_frame,
            text="绘制对比曲线",
            command=self.draw_comparison,
        ).pack(side=tk.LEFT, padx=6)

        ttk.Button(
            button_frame,
            text="恢复完整视图",
            command=self.reset_view,
        ).pack(side=tk.LEFT, padx=6)

        ttk.Button(
            button_frame,
            text="清空图像",
            command=self.clear_plot,
        ).pack(side=tk.LEFT, padx=6)

        control_frame.columnconfigure(1, weight=1)

        # Matplotlib 图像
        figure_frame = ttk.Frame(self)
        figure_frame.pack(fill=tk.BOTH, expand=True)

        self.figure = Figure(figsize=(10, 6), dpi=100)
        self.ax = self.figure.add_subplot(111)

        self.ax.set_title("光谱曲线强度对比")
        self.ax.set_xlabel("波数 / cm⁻¹")
        self.ax.set_ylabel("强度")
        self.ax.grid(True, alpha=0.3)

        self.canvas = FigureCanvasTkAgg(
            self.figure,
            master=figure_frame,
        )
        self.canvas.draw()

        canvas_widget = self.canvas.get_tk_widget()
        canvas_widget.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # Matplotlib 自带工具栏
        toolbar_frame = ttk.Frame(figure_frame)
        toolbar_frame.pack(side=tk.TOP, fill=tk.X)

        self.toolbar = NavigationToolbar2Tk(
            self.canvas,
            toolbar_frame,
            pack_toolbar=False,
        )
        self.toolbar.update()
        self.toolbar.pack(side=tk.LEFT)

        # 监听鼠标滚轮，实现以鼠标所在位置为中心缩放
        self.canvas.mpl_connect("scroll_event", self.on_mouse_wheel)
        # 监听鼠标拖动事件
        self.canvas.mpl_connect("button_press_event", self.on_mouse_press)
        self.canvas.mpl_connect("motion_notify_event", self.on_mouse_move)
        self.canvas.mpl_connect("button_release_event", self.on_mouse_release)
        # 状态栏
        status_bar = ttk.Label(
            self,
            textvariable=self.status_text,
            anchor="w",
            relief=tk.SUNKEN,
            padding=6,
        )
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def on_mouse_press(self, event):
        """
        鼠标左键按下，开始拖动整个坐标视图。
        """
        # 只有在绘图区内按下鼠标左键才执行
        if event.inaxes != self.ax or event.button != 1:
            return

        # 如果工具栏的放大或平移模式已经开启，
        # 则交给工具栏处理，避免两个功能冲突
        if self.toolbar.mode:
            return

        self.is_dragging = True

        # 记录鼠标按下时的像素坐标
        self.drag_start_pixel_x = event.x
        self.drag_start_pixel_y = event.y

        # 记录鼠标按下时的坐标轴范围
        self.drag_start_xlim = self.ax.get_xlim()
        self.drag_start_ylim = self.ax.get_ylim()

        self.status_text.set("正在拖动曲线视图……")


    def on_mouse_move(self, event):
        """
        鼠标移动时，根据移动距离平移坐标轴。
        """
        if not self.is_dragging:
            return

        if event.inaxes != self.ax:
            return

        if (
            self.drag_start_pixel_x is None
            or self.drag_start_pixel_y is None
            or self.drag_start_xlim is None
            or self.drag_start_ylim is None
        ):
            return

        # 鼠标移动的像素距离
        dx_pixel = event.x - self.drag_start_pixel_x
        dy_pixel = event.y - self.drag_start_pixel_y

        # 绘图区的像素宽度和高度
        axes_width = self.ax.bbox.width
        axes_height = self.ax.bbox.height

        if axes_width == 0 or axes_height == 0:
            return

        # 鼠标按下时横纵坐标的数据范围
        x_range = self.drag_start_xlim[1] - self.drag_start_xlim[0]
        y_range = self.drag_start_ylim[1] - self.drag_start_ylim[0]

        # 将像素移动距离换算为数据坐标移动距离
        dx_data = dx_pixel / axes_width * x_range
        dy_data = dy_pixel / axes_height * y_range

        # 更新坐标轴范围
        self.ax.set_xlim(
            self.drag_start_xlim[0] - dx_data,
            self.drag_start_xlim[1] - dx_data,
        )

        self.ax.set_ylim(
            self.drag_start_ylim[0] - dy_data,
            self.drag_start_ylim[1] - dy_data,
        )

        self.canvas.draw_idle()


    def on_mouse_release(self, event):
        """
        鼠标左键松开，结束拖动。
        """
        if event.button != 1:
            return

        self.is_dragging = False
        self.drag_start_pixel_x = None
        self.drag_start_pixel_y = None
        self.drag_start_xlim = None
        self.drag_start_ylim = None

        self.status_text.set(
            "拖动结束。左键拖动视图，滚轮放大或缩小。"
        )

    def select_file(self, file_number):
        """选择光谱 TXT 文件。"""
        path = filedialog.askopenfilename(
            title=f"选择光谱文件 {file_number}",
            filetypes=[
                ("TXT 光谱文件", "*.txt"),
                ("CSV 文件", "*.csv"),
                ("所有文件", "*.*"),
            ],
        )

        if not path:
            return

        if file_number == 1:
            self.file1_path.set(path)
        else:
            self.file2_path.set(path)

        self.status_text.set(f"已选择文件：{os.path.basename(path)}")

    @staticmethod
    def read_text_with_fallback(file_path):
        """
        尝试使用多种编码读取文件。

        支持：
        - UTF-8
        - UTF-8 BOM
        - GBK
        - GB18030
        """
        encodings = ["utf-8-sig", "utf-8", "gb18030", "gbk"]

        last_error = None

        for encoding in encodings:
            try:
                with open(file_path, "r", encoding=encoding) as file:
                    return file.readlines()
            except UnicodeDecodeError as error:
                last_error = error

        raise ValueError(
            f"无法识别文件编码：{file_path}\n原始错误：{last_error}"
        )

    @classmethod
    def read_spectrum_file(cls, file_path):
        """
        读取“波数,强度”格式的光谱文件。

        支持分隔符：
        - 英文逗号
        - 中文逗号
        - 制表符
        - 空格
        - 分号

        自动跳过：
        - 空行
        - 表头
        - 无法转换为数字的行
        """
        lines = cls.read_text_with_fallback(file_path)

        x_data = []
        y_data = []

        for line_number, line in enumerate(lines, start=1):
            line = line.strip()

            if not line:
                continue

            # 将中文逗号替换为英文逗号
            line = line.replace("，", ",")

            # 按逗号、分号、制表符或连续空格拆分
            parts = re.split(r"[,;\t\s]+", line)

            if len(parts) < 2:
                continue

            try:
                x_value = float(parts[0])
                y_value = float(parts[1])
            except ValueError:
                # 可能是“波数,强度”等表头，直接跳过
                continue

            if not np.isfinite(x_value) or not np.isfinite(y_value):
                continue

            x_data.append(x_value)
            y_data.append(y_value)

        if len(x_data) < 2:
            raise ValueError(
                f"文件中没有读取到足够的有效数据：\n{file_path}\n"
                "请检查格式是否为：波数,强度"
            )

        x_array = np.asarray(x_data, dtype=float)
        y_array = np.asarray(y_data, dtype=float)

        # 按照波数从小到大排序
        sort_index = np.argsort(x_array)
        x_array = x_array[sort_index]
        y_array = y_array[sort_index]

        return x_array, y_array

    @staticmethod
    def check_x_axis(x1, x2):
        """
        检查两个光谱文件的横坐标是否一致。

        返回：
        - True：一致
        - False：不一致
        - 最大横坐标差值
        """
        if len(x1) != len(x2):
            return False, None

        differences = np.abs(x1 - x2)
        max_difference = float(np.max(differences))

        # 允许极小的浮点数误差
        is_equal = np.allclose(
            x1,
            x2,
            rtol=1e-9,
            atol=1e-8,
        )

        return is_equal, max_difference

    @staticmethod
    def calculate_errors(y_reference, y_compare):
        """计算两个强度数组之间的误差指标。"""
        error = y_compare - y_reference
        absolute_error = np.abs(error)

        mae = float(np.mean(absolute_error))
        rmse = float(np.sqrt(np.mean(error ** 2)))
        max_error = float(np.max(absolute_error))

        # 决定系数 R²
        residual_sum = np.sum((y_reference - y_compare) ** 2)
        total_sum = np.sum(
            (y_reference - np.mean(y_reference)) ** 2
        )

        if total_sum == 0:
            r_squared = np.nan
        else:
            r_squared = float(1 - residual_sum / total_sum)

        return mae, rmse, max_error, r_squared

    def draw_comparison(self):
        """读取两个文件并绘制对比曲线。"""
        file1 = self.file1_path.get()
        file2 = self.file2_path.get()

        if not file1:
            messagebox.showwarning("提示", "请先选择光谱文件 1。")
            return

        if not file2:
            messagebox.showwarning("提示", "请先选择光谱文件 2。")
            return

        try:
            x1, y1 = self.read_spectrum_file(file1)
            x2, y2 = self.read_spectrum_file(file2)

            x_equal, max_x_difference = self.check_x_axis(x1, x2)

            if not x_equal:
                if len(x1) != len(x2):
                    detail = (
                        f"文件 1 数据点数：{len(x1)}\n"
                        f"文件 2 数据点数：{len(x2)}"
                    )
                else:
                    detail = (
                        f"最大横坐标差值："
                        f"{max_x_difference:.10g}"
                    )

                messagebox.showerror(
                    "横坐标不一致",
                    "两个光谱文件的横坐标不完全一致，"
                    "无法直接进行逐点强度误差比较。\n\n"
                    + detail,
                )
                return

            mae, rmse, max_error, r_squared = (
                self.calculate_errors(y1, y2)
            )

            self.ax.clear()

            file1_name = os.path.basename(file1)
            file2_name = os.path.basename(file2)

            self.ax.plot(
                x1,
                y1,
                linewidth=1.4,
                label=f"光谱 1：{file1_name}",
            )

            self.ax.plot(
                x2,
                y2,
                linewidth=1.2,
                linestyle="--",
                label=f"光谱 2：{file2_name}",
            )

            self.ax.set_title("两条光谱曲线强度对比")
            self.ax.set_xlabel("波数 / cm⁻¹")
            self.ax.set_ylabel("强度")
            self.ax.grid(True, alpha=0.3)
            self.ax.legend(loc="best")

            # 在图中显示误差指标
            error_text = (
                f"数据点数：{len(x1)}\n"
                f"MAE：{mae:.6g}\n"
                f"RMSE：{rmse:.6g}\n"
                f"最大绝对误差：{max_error:.6g}\n"
                f"R²：{r_squared:.6g}"
            )

            self.ax.text(
                0.02,
                0.98,
                error_text,
                transform=self.ax.transAxes,
                verticalalignment="top",
                bbox={
                    "boxstyle": "round",
                    "alpha": 0.8,
                },
            )

            self.figure.tight_layout()
            self.canvas.draw()

            # 保存初始显示范围，用于“恢复完整视图”
            self.original_xlim = self.ax.get_xlim()
            self.original_ylim = self.ax.get_ylim()

            self.status_text.set(
                f"绘制完成｜MAE={mae:.6g}｜"
                f"RMSE={rmse:.6g}｜"
                f"最大误差={max_error:.6g}｜"
                f"R²={r_squared:.6g}"
            )

        except Exception as error:
            messagebox.showerror(
                "读取或绘图失败",
                str(error),
            )
            self.status_text.set("绘图失败，请检查文件格式。")

    def on_mouse_wheel(self, event):
        """
        鼠标滚轮缩放。

        向上滚动：放大
        向下滚动：缩小
        """
        if event.xdata is None or event.ydata is None:
            return

        current_xlim = self.ax.get_xlim()
        current_ylim = self.ax.get_ylim()

        x_center = event.xdata
        y_center = event.ydata

        if event.button == "up":
            scale_factor = 0.8
        elif event.button == "down":
            scale_factor = 1.25
        else:
            return

        new_x_width = (
            current_xlim[1] - current_xlim[0]
        ) * scale_factor

        new_y_height = (
            current_ylim[1] - current_ylim[0]
        ) * scale_factor

        x_relative = (
            x_center - current_xlim[0]
        ) / (
            current_xlim[1] - current_xlim[0]
        )

        y_relative = (
            y_center - current_ylim[0]
        ) / (
            current_ylim[1] - current_ylim[0]
        )

        new_x_min = x_center - new_x_width * x_relative
        new_x_max = x_center + new_x_width * (1 - x_relative)

        new_y_min = y_center - new_y_height * y_relative
        new_y_max = y_center + new_y_height * (1 - y_relative)

        self.ax.set_xlim(new_x_min, new_x_max)
        self.ax.set_ylim(new_y_min, new_y_max)

        self.canvas.draw_idle()

    def reset_view(self):
        """恢复绘制完成时的完整显示范围。"""
        if self.original_xlim is None or self.original_ylim is None:
            return

        self.ax.set_xlim(self.original_xlim)
        self.ax.set_ylim(self.original_ylim)

        self.canvas.draw_idle()
        self.status_text.set("已恢复完整视图。")

    def clear_plot(self):
        """清空当前图像。"""
        self.ax.clear()
        self.ax.set_title("光谱曲线强度对比")
        self.ax.set_xlabel("波数 / cm⁻¹")
        self.ax.set_ylabel("强度")
        self.ax.grid(True, alpha=0.3)

        self.original_xlim = None
        self.original_ylim = None

        self.canvas.draw_idle()
        self.status_text.set("图像已清空。")


def main():
    app = SpectrumCompareApp()
    app.mainloop()


if __name__ == "__main__":
    main()