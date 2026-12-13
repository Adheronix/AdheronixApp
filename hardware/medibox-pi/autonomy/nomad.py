"""Pretrained NoMaD experiment only; no motor interface and no random exploration."""
from collections import deque
from .models import artifact
import sys


class NoMaDBenchmark:
    def __init__(self, assets, threads=2):
        import torch
        import yaml
        from diffusers.schedulers.scheduling_ddpm import DDPMScheduler
        sys.path.insert(0,str(artifact(assets/'visualnav-transformer'/'train')))
        sys.path.insert(0,str(artifact(assets/'diffusion_policy')))
        from vint_train.models.nomad.nomad import NoMaD,DenseNetwork
        from vint_train.models.nomad.nomad_vint import NoMaD_ViNT,replace_bn_with_gn
        from diffusion_policy.model.diffusion.conditional_unet1d import ConditionalUnet1D
        torch.set_num_threads(threads)
        torch.manual_seed(0)
        config=yaml.safe_load((assets/'visualnav-transformer/train/config/nomad.yaml').read_text())
        encoder=replace_bn_with_gn(NoMaD_ViNT(obs_encoding_size=config['encoding_size'],context_size=config['context_size'],
            mha_num_attention_heads=config['mha_num_attention_heads'],mha_num_attention_layers=config['mha_num_attention_layers'],
            mha_ff_dim_factor=config['mha_ff_dim_factor']))
        noise=ConditionalUnet1D(input_dim=2,global_cond_dim=config['encoding_size'],down_dims=config['down_dims'],cond_predict_scale=config['cond_predict_scale'])
        self.model=NoMaD(encoder,noise,DenseNetwork(config['encoding_size']))
        self.model.load_state_dict(torch.load(artifact(assets/'nomad.pth'),map_location='cpu',weights_only=True),strict=True)
        self.model.eval()
        self.scheduler=DDPMScheduler(num_train_timesteps=config['num_diffusion_iters'],beta_schedule='squaredcos_cap_v2',clip_sample=True,prediction_type='epsilon')
        self.config,self.torch=config,torch
        self.context=deque(maxlen=config['context_size']+1)

    def __call__(self, frame):
        import cv2
        import numpy as np
        t=self.torch
        image=cv2.cvtColor(cv2.resize(frame,(96,96)),cv2.COLOR_BGR2RGB)
        tensor=t.from_numpy(np.ascontiguousarray(image.transpose(2,0,1))).float()[None]/255
        tensor=(tensor-t.tensor([.485,.456,.406])[None,:,None,None])/t.tensor([.229,.224,.225])[None,:,None,None]
        self.context.append(tensor)
        while len(self.context)<self.context.maxlen:
            self.context.append(tensor)
        with t.inference_mode():
            embedding=self.model('vision_encoder',obs_img=t.cat(list(self.context),dim=1),goal_img=tensor,input_goal_mask=t.zeros(1,dtype=t.long))
            self.model('dist_pred_net',obsgoal_cond=embedding)
            # Match upstream deployment batch: 8 sampled trajectories, 10 denoising steps.
            action=t.randn((8,self.config['len_traj_pred'],2))
            self.scheduler.set_timesteps(self.config['num_diffusion_iters'])
            for step in self.scheduler.timesteps:
                prediction=self.model('noise_pred_net',sample=action,timestep=step,global_cond=embedding.repeat(8,1))
                action=self.scheduler.step(model_output=prediction,timestep=step,sample=action).prev_sample
            return action.numpy()
