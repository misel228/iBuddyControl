#!/usr/bin/python
import usb
import time
import libxml2
import time
import sys
import os

fileName = 'effects.xml'
possiblePaths = ['.', '/usr/share/iBuddyControl', '/usr/local/share/iBuddyControl']

for path in possiblePaths:
	completePath = path + "/" + fileName
	if os.path.isfile(completePath):
		doc = libxml2.parseFile(completePath)
		break

myleds = {
	'red' : 16,
	'green' : 32,
	'blue' : 64,
	'heart' : 128
}

stop = 255
wing_up = 8
wing_down = 4
body_left = 2
body_right = 1

flapDelay = 100
wiggleDelay = 2


class BuddyDevice:
	SETUP   = (0x22, 0x09, 0x00, 0x02, 0x01, 0x00, 0x00, 0x00)
	MESS    = (0x55, 0x53, 0x42, 0x43, 0x00, 0x40, 0x02)

	LEFT = 1
	RIGHT = 1

	finalMess = 0xFF

	def __init__(self, battery):
		try:
			self.dev=UsbDevice(0x1130, 0x0002, battery)
			self.dev.open()
			self.dev.handle.reset()
		except NoBuddyException, e:
			raise NoBuddyException()

	def setHeadColor(self, red, green, blue):
		#knock bits out finalMess
		re = red << 4
		gr = green << 5
		bl = blue << 6
		tmp = re | gr | bl
		self.finalMess = self.finalMess ^ tmp

	def setHeart(self, status):
		st = status << 7
		self.finalMess = self.finalMess ^ st

	def pumpMessage(self):
		self.send(self.finalMess)

	def resetMessage(self):
		self.finalMess = 0xFF

	def flick(self, direction):
		di = 0
		if (direction == self.RIGHT):
			di = 2
		elif(direction == self.LEFT):
			di = 1
		self.finalMess = self.finalMess ^ di


	def send(self, inp):
		self.dev.handle.controlMsg(0x21, 0x09, self.SETUP, 0x02, 0x01)
		self.dev.handle.controlMsg(0x21, 0x09, self.MESS+(inp,), 0x02, 0x01)


class NoBuddyException(Exception): pass

class UsbDevice:
	def __init__(self, vendor_id, product_id, skip):
		busses = usb.busses()
		self.handle = None
		count = 0
		for bus in busses:
			devices = bus.devices
			for dev in devices:
				if dev.idVendor==vendor_id and dev.idProduct==product_id:
					if count==skip:
						print "vend :%s   prod: %s" % (dev.idVendor, dev.idProduct)
						self.dev = dev
						self.conf = self.dev.configurations[0]
						self.intf = self.conf.interfaces[0][0]
						self.endpoints = []
						for endpoint in self.intf.endpoints:
							self.endpoints.append(endpoint)
							#print "endpoint"
						return
					else:
						count=count+1
		raise NoBuddyException()

	def open(self):
		if self.handle:
			self.handle = None
		self.handle = self.dev.open()
		try:
			self.handle.detachKernelDriver(0)
			self.handle.detachKernelDriver(1)
		except Exception:
			print "."
		self.handle.setConfiguration(self.conf)
		self.handle.claimInterface(self.intf)
		self.handle.setAltInterface(self.intf)


print "Starting search..."
deviceList = []
for devices in range(10):
	try:
		deviceList.append(BuddyDevice(devices))
	except NoBuddyException, e:
		print "."

for url in doc.xpathEval("//*[@name='"+ sys.argv[1] + "']"):
	for effect in url.children:
		#skip whitespace
		if(effect.isBlankNode()):
			continue

		action = 0
		#set the LEDs
		for led in myleds.keys():
			if ((effect.prop(led) is None) or (effect.prop(led) != "on")):
				continue
			#if (effect.prop(led) != "on"):
			#	continue
			#print led + "=" + effect.prop(led)
			action ^= myleds[led]

		#print action
		# duration must be determined before wiggles and flaps are defined
		if effect.prop('duration'):
			#print effect.prop('duration')
			wait = int(effect.prop('duration'))

		doFlap = effect.prop('flap') and effect.prop('flap') == 'on'
		doWiggle = effect.prop('wiggle') and effect.prop('wiggle') == 'on'

		if (doWiggle) or (doFlap):
			i = 0
			if(doWiggle):
				action ^= body_left
			if(doFlap):
				action ^= wing_down
			while (i * flapDelay) < wait:
				i += 1
				smallWait = flapDelay / 1000.0
				#print(smallWait)
				if(doWiggle and (i % wiggleDelay) == 0):
					action ^= body_left
					action ^= body_right
				if(doFlap):
					action ^= wing_down
					action ^= wing_up
				#print action
				deviceList[0].finalMess = action ^ stop
				deviceList[0].pumpMessage()
				time.sleep(smallWait)
		else:
			#print action
			deviceList[0].finalMess = action ^ stop
			deviceList[0].pumpMessage()
			if effect.prop('duration'):
				time.sleep(wait / 1000.0)
				deviceList[0].resetMessage()
				deviceList[0].pumpMessage()

