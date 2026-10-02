"""Selector de píxeles con clic y teclado, sin dependencias ni servicios externos."""
import base64

import cv2
import streamlit.components.v2 as components

from calibration import click_coordinates

PICKER_JS = """
export default function(component) {
 const {data, parentElement, setTriggerValue}=component;
 const canvas=parentElement.querySelector('canvas');
 const output=parentElement.querySelector('output');
 const ctx=canvas.getContext('2d');
 const image=new Image();
 canvas.width=data.width;canvas.height=data.height;
 let x=data.x,y=data.y;
 function draw(){
  ctx.drawImage(image,0,0);ctx.strokeStyle='#ffd600';ctx.lineWidth=Math.max(2,data.width/350);
  ctx.beginPath();ctx.moveTo(x-14,y);ctx.lineTo(x+14,y);ctx.moveTo(x,y-14);ctx.lineTo(x,y+14);ctx.stroke();
  output.textContent=`Marca: X ${x}, Y ${y} píxeles. ${data.label}`;
 }
 function send(){draw();setTriggerValue('point',{x,y});}
 image.onload=draw;image.src=data.image;
 canvas.onclick=(e)=>{
  const rect=canvas.getBoundingClientRect();
  x=Math.max(0,Math.min(data.width-1,Math.floor((e.clientX-rect.left)*data.width/rect.width)));
  y=Math.max(0,Math.min(data.height-1,Math.floor((e.clientY-rect.top)*data.height/rect.height)));
  send();
 };
 canvas.onkeydown=(e)=>{
  const moves={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
  if(moves[e.key]){e.preventDefault();let [dx,dy]=moves[e.key];const step=e.shiftKey?10:1;
   x=Math.max(0,Math.min(data.width-1,x+dx*step));y=Math.max(0,Math.min(data.height-1,y+dy*step));draw();
  }else if(e.key==='Enter'||e.key===' '){e.preventDefault();send();}
 };
 return ()=>{canvas.onclick=null;canvas.onkeydown=null;image.onload=null;};
}
"""

picker = components.component('barra_click',
    html='<canvas tabindex="0" role="img" aria-label="Fotograma interactivo: marque con un clic; use flechas para ajustar e Intro para confirmar"></canvas><output aria-live="polite"></output>',
    css='canvas{display:block;width:100%;height:auto;cursor:crosshair;border-radius:8px;}canvas:focus{outline:3px solid #58a6ff;}output{display:block;margin-top:8px;font-size:14px;}',
    js=PICKER_JS)


def pick_pixel(frame, x, y, label, key):
    height, width = frame.shape[:2]
    ok, encoded = cv2.imencode('.jpg', frame)
    if not ok:
        raise ValueError('No se pudo mostrar el fotograma.')
    image = 'data:image/jpeg;base64,' + base64.b64encode(encoded).decode('ascii')
    result = picker(data=dict(image=image, width=width, height=height, x=x, y=y, label=label),
                    key=key, on_point_change=lambda: None)
    return click_coordinates(result.point, width, height) if result.point else None
