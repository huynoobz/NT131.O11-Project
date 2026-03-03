#!/usr/bin/python3

import smbus2
from mlx90614 import MLX90614
import smbus
import time
import RPi.GPIO as GPIO
import socket
import sys
import threading

pinLED=11
lux=10
temp=28

if(len(sys.argv) == 5):
  ipManager=sys.argv[1]
  pinLED= int(sys.argv[2])
  lux= float(sys.argv[3])
  temp=float(sys.argv[4])
else:
  print("Usage: ./bh_mlx.py ip_manager LED_GPIO LUX_standard temp_standard")
  exit(1)

GPIO.setmode(GPIO.BOARD)
GPIO.setup(pinLED,GPIO.OUT)

bus2 = smbus2.SMBus(1)
bus = smbus.SMBus(1)
mlx = MLX90614(bus, address=0x5A)
bhInside=0x23
bhOutside=0x5c
bhOutCD=0

lightOn = GPIO.input(pinLED)
auto=1

def convertToNumber(data):
  result=(data[1] + (256 * data[0])) / 1.2
  return (result)

def readLight(addr):
  data = bus.read_i2c_block_data(addr,0x20)
  return convertToNumber(data)

def turnLight(on):
 global lightOn
 lightOn = on
 GPIO.output(pinLED,on)
 with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
  if on:
   sock.sendto("on".encode('utf-8'), (ipManager, 4))
  else:
   sock.sendto("off".encode('utf-8'), (ipManager, 4))

def listenUDP():
  global auto

  udp_socket=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
  udp_socket.bind(("0.0.0.0",4))

  while True:
    data, addr=udp_socket.recvfrom(1024)
    if(addr[0]!=ipManager):
      continue

    mess=data.decode()
    args=mess.split()
    if(args[0]=="auto"):
      auto=1
    elif(args[0]=="manual"):
      auto=0
      if(args[1]=="on"):
        turnLight(1)
      elif(args[1]=="off"):
        turnLight(0)
    elif(args[0]=="hello"):
        turnLight(lightOn)

udp_thread = threading.Thread(target=listenUDP)
udp_thread.daemon = True
udp_thread.start()

while True:
    lightValIn=readLight(bhInside)
    lightValOut=readLight(bhOutside)
    tempVal=mlx.get_obj_temp()
    #print(lightValIn,tempVal,lightOn)
    if(auto):
      if(tempVal>=temp and lightValIn<=lux and lightOn==0):
        turnLight(1)
      elif(tempVal<temp and lightOn==1):
        turnLight(0)
      elif(bhOutCD==0 and lightValOut>lux and lightOn==1):
        turnLight(0)
        time.sleep(0.25)
        if(readLight(bhInside)<=lux):
          turnLight(1)
          bhOutCD=2*1*60*60

    if(bhOutCD>0):
      bhOutCD-=1
    time.sleep(0.5)