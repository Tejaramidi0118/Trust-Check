"""DDA ViT-L/14 loader for 336px inference. Official Inference scripts at
roy-ch/Dual-Data-Alignment 08d6b414a33826403b9096cfdb7758d5eae12dbb.
Load the published DINOv2 weights directly. No torch.hub code execution.
"""
from functools import partial
import torch
from torch import nn
from timm.models.vision_transformer import VisionTransformer

def build(path):
    src=torch.load(path,map_location='cpu',weights_only=True,mmap=True)['model']
    state={}
    merged=0
    for key,tensor in src.items():
        if key=='base_model.model.mask_token' or '.lora.' in key:continue
        name=key.removeprefix('base_model.model.').replace('base_model.fc.','head.')
        if name.endswith('.original_layer.weight'):
            prefix=key.split('.original_layer.')[0]
            a,b=[src[prefix+'.lora.lora_'+suffix] for suffix in ['A','B']]
            assert a.shape[0]==b.shape[1]==8
            # LoRA alpha=1, rank=8. Check the folded projection against the unfused form.
            inp=torch.linspace(-1,1,a.shape[1]).unsqueeze(0)
            w=tensor+b@a/8
            torch.testing.assert_close(inp@w.T,inp@tensor.T+(inp@a.T)@b.T/8,atol=2e-5,rtol=2e-5)
            tensor=w
            merged+=1
        if name=='pos_embed':
            assert tensor.shape==(1,1370,1024)
            patches=tensor[:,1:].reshape(1,37,37,1024).permute(0,3,1,2)
            pos=nn.functional.interpolate(patches,scale_factor=(24.1/37,24.1/37),mode='bicubic',align_corners=False,antialias=False)
            tensor=torch.cat([tensor[:,:1],pos.flatten(2).transpose(1,2)],1)
        state[name.replace('.original_layer.','.')]=tensor
    assert merged==96
    model=VisionTransformer(img_size=336,patch_size=14,embed_dim=1024,depth=24,
              num_heads=16,num_classes=1,init_values=1.,norm_layer=partial(nn.LayerNorm,eps=1e-6),weight_init='skip')
    model.load_state_dict(state,strict=True,assign=True)
    return model
