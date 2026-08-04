6#!/usr/bin/python3  
# title           :SMCU test utility
# description     :simple tool to test the smcu. smcu is a microcontroller used to contoller thrusters and lights
# author          :Elanthamizhan Subramanian
# date            :18/4/2022
# version         :1.0
# notes           :install pyserial and CRC using pip install
# python_version  :3.x
# ==============================================================================

import time
from threading import  Thread
import time
import serial
import sys

from crc import CrcCalculator, Crc16
crc_calculator = CrcCalculator(Crc16.CCITT)

smcu_data_request_id = 60 # query id; for query id refer protocol document and this is ROV specific
smcu_identifier = 0x23 # hex valuse of '#=23',%=25,*=2a


event_input_flag = True
event_execution_flag = True
event_stop = 1000


'''
SMCU Worker
For the SMCU to respond for the instruction. Event ID and Data should be framed in specific pattern
identifier,even id, event value high byte, event value low byte, checksum high byte, checksum low byte
'''
class SMCU_WORKER(Thread):

    def __init__(self, port, baud):

        Thread.__init__(self)

        self.identifier    = smcu_identifier # Hex of '#'
        self.dataRequestID = smcu_data_request_id
        self.readSerial =''
 
        self.SMCU = serial.Serial(
            port="COM314",\
            baudrate=115200,\
            parity=serial.PARITY_NONE,\
            stopbits=serial.STOPBITS_ONE,\
            bytesize=serial.EIGHTBITS,\
            timeout=0
            )
        # self.SMCU = serial.Serial(
        #     port=port,\
        #     baudrate=baud,\
        #     parity=serial.PARITY_NONE,\
        #     stopbits=serial.STOPBITS_ONE,\
        #     bytesize=serial.EIGHTBITS,\
        #     timeout=0
        #     )

    def send_to_smcu(self,id,data):

        data = data.to_bytes(2,byteorder='big')
        highByte = data[0]
        lowByte =  data[1]
        command = [self.identifier,id,highByte,lowByte]
        crc = crc_calculator.calculate_checksum(command)
        checksum = crc.to_bytes(2,byteorder='big')
        checksum1 = checksum[0]
        checksum2 = checksum[1]
        command = [self.identifier, id, highByte, lowByte,checksum1,checksum2]
        transferPacket = bytes([command[0], command[1], command[2], command[3], command[4], command[5]])
        self.SMCU.write(transferPacket)
           
print()
print("************************************************")
print("SMCU test utility V1.0")
#print("If your runnuing the script in windows enter COMx, in linux enter /dev/ttyUSBx or /dev/ttyACMx")
#print("Enter the time in seconds")
print("Author: Elanthamizhan Subramanian")
print("************************************************")
print()

print("COMx for windows (or) /dev/ttyUSBx (or) /dev/ttyACMx for linux; where x is port no")
print("BaudRate, Event ID, Event value and Stop value. Find these values from the ROV protocol document")

smcu_port =  "COM314"#input("Enter SMCU port: ")
smcu_baud = 115200 #int(input("Enter SMCU baudrate: "))
smcuObj = SMCU_WORKER(smcu_port,smcu_baud)


while event_input_flag:
  
    event_id = int(input("Enter event ID: "))
    event_value = int(input("Enter run value: "))

    if event_id is not smcu_data_request_id:
        print("Thursters-->Forward: 1001(min) to 2000(max) & Backward: 999(min) to 0(max)")
        print("Lights-->1000(min) to 2000(max)")
    else:
        event_value = 1200
    event_time = int(input("Enter run time in secs: "))
    event_input_flag = False
    event_execution_flag = True
    print()
    print("Sending to SMCU -->","Event ID:",event_id,"Event Value:",event_value)
    start_time = time.time()

    while event_execution_flag:
        current_time_secs = round(time.time()-start_time)
        
        if event_id == smcu_data_request_id:
            read_smcu_data = smcuObj.send_to_smcu(smcu_data_request_id,event_value)
            readSerial = smcuObj.SMCU.readline()
            print("Reading from SMCU <--", readSerial)
            time.sleep(0.1)
        else:
            smcuObj.send_to_smcu(event_id,event_value)
       
        if current_time_secs == event_time:
            event_execution_flag = False
            current_time_secs = 0
            if event_id is not smcu_data_request_id:
                if event_value > 1000:
                    print("Slowing down the thrusters or reducing brightness...Wait!!!")
                    for x in range(event_value,event_stop-10, -10):
                        #print(x)
                        smcuObj.send_to_smcu(event_id,x)
                        time.sleep(0.4)
                elif event_value < 1000 :
                    print("Slowing down the thrusters or reducing brightness...Wait!!!")
                    for x in range(event_value,event_stop-10, -10):
                        print(x)
                        smcuObj.send_to_smcu(event_id,x)
                        time.sleep(0.4)
            exit = input("Enter any key to continue with new inputs or N to exit:")
            time.sleep(0.1)
            print()
            if exit == "N":
                exit =""
                event_input_flag = False
                print("Exiting SMCU test utility V1.0")
                sys.exit()
            else:
                exit =""
                event_input_flag = True
        
# End of the code


    
