import encoder_lite as ecl
import os
import cv2
import numpy as np


def get_image_files():
    """
    获取input/image文件夹中的图片文件列表
    """
    image_folder = "input/image"
    image_files = []

    # 确保image文件夹存在
    if not os.path.exists(image_folder):
        print(f"错误：{image_folder}文件夹不存在")
        return []

    # 获取所有图片文件
    for file in os.listdir(image_folder):
        file_path = os.path.join(image_folder, file)
        if os.path.isfile(file_path) and file.lower().endswith(
            (".png", ".jpg", ".jpeg")
        ):
            image_files.append(file)

    if not image_files:
        print("错误：input/image文件夹中没有找到图片文件")
        return []

    return image_files


def calculate_image_capacity(image_path):
    """
    计算图片容量（以位为单位）
    """
    # 使用imdecode读取图片，避免中文路径问题
    try:
        with open(image_path, "rb") as f:
            img_array = np.frombuffer(f.read(), np.uint8)
            img = cv2.imdecode(img_array, cv2.IMREAD_UNCHANGED)

        if img is None:
            print(f"错误：无法读取图片文件 {image_path}")
            return 0

        height, width, channels = img.shape
        return height * width * channels
    except Exception as e:
        print(f"读取图片时发生错误：{e}")
        return 0


def calculate_segment_capacities(image_files, file_name):
    """
    计算每个图片段的数据容量
    """
    segment_capacities = []

    for i, image_file in enumerate(image_files):
        image_path = f"input/image/{image_file}"
        image_capacity = calculate_image_capacity(image_path)

        if image_capacity == 0:
            continue  # 跳过无法读取的图片

        # 构建分段文件名并计算头部信息长度
        segment_file_name = f"{file_name}/{i}"
        header_length = len(ecl.build_header_info(segment_file_name, 0, mode=True))

        # 计算可用于数据的容量
        data_capacity = image_capacity - header_length
        segment_capacities.append(data_capacity)

    return segment_capacities


def split_data_into_segments(data_list, segment_capacities):
    """
    将数据分割成多个段
    """
    data_segments = []
    remaining_data = data_list.copy()

    for capacity in segment_capacities:
        if not remaining_data:
            break

        # 取出当前段的数据
        segment_data = remaining_data[:capacity]
        data_segments.append(segment_data)

        # 更新剩余数据
        remaining_data = remaining_data[capacity:]

    return data_segments


def encode_and_save_segment(image_file, file_name, segment_index, segment_data):
    """
    编码并保存单个数据段到图片中
    """
    print("-" * 10)
    # 构建分段文件名
    segment_file_name = f"{file_name}/{segment_index}"

    # 构建头部信息
    header = ecl.build_header_info(segment_file_name, len(segment_data), mode=True)
    full_data = header + segment_data

    # 使用imdecode加载图片，避免中文路径问题
    try:
        image_path = f"input/image/{image_file}"
        with open(image_path, "rb") as f:
            img_array = np.frombuffer(f.read(), np.uint8)
            img = cv2.imdecode(img_array, cv2.IMREAD_UNCHANGED)

        if img is None:
            print(f"错误：无法读取图片文件 {image_path}")
            return None
    except Exception as e:
        print(f"读取图片时发生错误：{e}")
        return None

    #
    height, width, channels = img.shape
    print(f"图片尺寸：{width}x{height}, 通道数：{channels}")

    # 编码图片
    encoded_img, _ = ecl.embed_bits_into_image(img, full_data)
    if encoded_img is None:
        print(f"错误：第{segment_index + 1}张图片编码失败")
        return None

    # 保存图片
    output_path = f"output/image/{image_file.split('.')[0]}.png"
    success = ecl.save_image(encoded_img, output_path)
    if success:
        print(f"成功编码第{segment_index + 1}段数据到 {output_path}")
        print(
            f"数据利用率：{len(full_data)}/{height * width * channels} ({(len(full_data) / (height * width * channels)) * 100:.2f}%)"
        )
        return True  # 返回True表示成功，而不是返回图片数组
    else:
        print(f"错误：保存第{segment_index + 1}张图片失败")
        return False


def process_large_file(img, data_list, file_name, image_files):
    """
    处理大文件，分多张图片存储
    """

    # 计算每个段的数据容量
    segment_capacities = calculate_segment_capacities(image_files, file_name)

    # 将数据分割成多个段
    data_segments = split_data_into_segments(data_list, segment_capacities)

    # 编码并保存每个数据段
    success_count = 0

    for i, (image_file, segment_data) in enumerate(zip(image_files, data_segments)):
        if i >= len(data_segments):
            break

        success = encode_and_save_segment(image_file, file_name, i, segment_data)

        if success:
            success_count += 1

    print(f"大文件分段编码完成，共使用了{success_count}张图片")


def main():
    """
    主函数
    """
    # 获取图片文件列表
    image_files = get_image_files()
    if not image_files:
        return

    # 尝试编码到单张图片
    img, data_list, file_name = ecl.encoder(
        input_file="input/create-process.exe",
        image_file=f"input/image/{image_files[0]}",  # 使用image文件夹中的图片
        output_file="output/output.png",
    )

    if (img is True) or (img is None):
        print("完成")
        return

    # 到这说明数据较大，得分多张图片加密
    print(f"文件过大，需要分段存储: {file_name}")

    # 处理大文件
    process_large_file(img, data_list, file_name, image_files)


if __name__ == "__main__":
    main()
