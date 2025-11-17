import encoder_lite as ecl
import os
import cv2
import numpy as np


def get_files(file_path, suffix):
    """
    获取input/image文件夹中的图片文件列表
    """

    files = []

    # 确保文件夹存在
    if not os.path.exists(file_path):
        print(f"错误：{file_path}文件夹不存在")
        return []

    # 获取所有文件
    for file in os.listdir(file_path):
        file_full_path = os.path.join(file_path, file)
        if os.path.isdir(file_full_path):
            continue

        # 如果未指定suffix或suffix为空，返回所有文件
        if suffix is None or not suffix:
            files.append(file)
        # 否则按后缀筛选
        elif file.lower().endswith(suffix):
            files.append(file)

    if not files:
        print(f"错误：{file_path}文件夹中没有文件")
        return []

    return files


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
        segment_file_name = f"{file_name}/{i}/{len(image_files)}"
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


def encode_and_save_segment(
    image_file,
    file_name,
    segment_index,
    total_segments,
    segment_data,
    filename_source,
):
    """
    编码并保存单个数据段到图片中
    """
    print("-" * 10)
    # 构建分段文件名
    segment_file_name = f"{file_name}/{segment_index}/{total_segments}"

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

    #
    if filename_source == "data":
        output_path = f"output/image/{file_name}-{segment_index}.png"
    elif filename_source == "image":
        output_path = f"output/image/{image_file.split('.')[0]}.png"
    else:
        output_path = f"output/image/{filename_source}-{segment_index}.png"

    # 保存图片
    success = ecl.save_image(encoded_img, output_path)
    if success:
        print(f"成功编码第{segment_index + 1}段数据到 {output_path}")
        print(
            f"数据利用率：{len(full_data)}/{height * width * channels} ({(len(full_data) / (height * width * channels)) * 100:.2f}%)"
        )
        return True  # 返回True表示成功，而不是返回图片数组
    else:
        print(f"错误：保存第{segment_index + 1}张图片失败")
        print("请检查output/image路径是否存在")
        return False


def process_large_file(img, data_list, file_name, image_files, filename_source):
    """
    处理大文件，分多张图片存储
    """

    # 计算每个段的数据容量
    segment_capacities = calculate_segment_capacities(image_files, file_name)

    # 将数据分割成多个段
    data_segments = split_data_into_segments(data_list, segment_capacities)

    # 编码并保存每个数据段
    success_count = 0
    total_segments = len(data_segments)

    for i, (image_file, segment_data) in enumerate(zip(image_files, data_segments)):
        if i >= len(data_segments):
            break

        success = encode_and_save_segment(
            image_file, file_name, i, total_segments, segment_data, filename_source
        )

        if success:
            success_count += 1

    print(f"大文件分段编码完成，共使用了{success_count}张图片")


def encoder(
    input_path="input/",
    image_path="input/image",
    output_path="output/image",
    filename_source="data",
):
    """
    主函数
    """
    # 获取图片文件列表
    image_files = get_files(image_path, (".png", ".jpg", ".jepg"))
    if not image_files:
        return

    # 获取数据文件列表
    input_files = get_files(input_path, ())
    if not input_files:
        return

    # 确保输出位置存在文件夹
    if not os.path.exists(output_path):
        os.makedirs(output_path)
        print(f"目录 '{output_path}' 已创建")

    for input_file in input_files:
        # 尝试编码到单张图片
        img, data_list, file_name = ecl.encoder(
            input_file=f"{input_path}/{input_file}",
            image_file=f"{image_path}/{image_files[0]}",  # 使用image文件夹中的图片
            output_file=f"{output_path}/{input_file}.png",
        )

        if (img is None) or (img is True):
            print("完成")
            print("=" * 15)
            continue

        # 到这说明数据较大，得分多张图片加密
        print(f"文件过大，需要分段存储: {file_name}")

        # 处理大文件
        process_large_file(img, data_list, file_name, image_files, filename_source)
        print(f"文件 {input_file} 编码完成")
        print("=" * 15)

    print("所有文件编码完成")
    print(f"共编码了{len(input_files)}个文件")


if __name__ == "__main__":
    encoder(
        input_path="input/data",
        image_path="input/image",
        output_path="output/image",
        filename_source="data",
    )
