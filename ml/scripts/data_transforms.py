from PIL import Image

class GestureCrop:
    """
    Remove top and bottom letterboxing and 
    extract a centered square Region of Interest

    Expected i/p ; PIL image, 640x480
    O/p : PIL image, 360x360    
    """

    def __call__(self,image: Image.Image) -> Image.Image:
        width, height = image.size
        left = int(width*0.21875)
        top = int(height*0.125)
        right = int(width*0.78125)
        bottom = int(height*0.875)

        return image.crop((left, top, right, bottom))