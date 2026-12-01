"""
Measurement classes for different types of measurements. Each measurement creates a new thread that runs until the
measurement has finished or was requested to stop. Measurements can send signals to both the Main script as well to a
separate DataHandling script. At the beginning of each measurements, parameter are read from Main script and remain
until the measurement has finished.
"""

import time
import re
from PyQt5 import QtCore
import numpy as np
import logging

logger=logging.getLogger(__name__)
# Measurement to acquire one spectrum
class AcquireMeasurement(QtCore.QThread):
    # set used signal types, destination is set in main script
    sendSpectrum = QtCore.pyqtSignal(np.ndarray, np.ndarray)
    sendProgress = QtCore.pyqtSignal(float)

    def __init__(self,devices, parameter):
        super(AcquireMeasurement, self).__init__()
        self.spectrometer = devices['spectrometer']
        self.wls = []  # preallocate wls array
        self.spec = []  # preallocate spec array
        self.terminate = False
        self.acquire_measurement = True

    def run(self):
        logger.info(time.strftime('%H:%M:%S') + ' Begin single spectrum acquisition')
        try:
            if not self.terminate:  # check whether stopping measurement is called
                self.sendProgress.emit(50)
                self.wls = np.array(self.spectrometer.get_wavelength())
                self.take_spectrum()
                logger.info(time.strftime('%H:%M:%S') + ' Finished')
        except Exception:
            logger.exception('Single spectrum acquisition failed')
        finally:
            """ Progress 100 is what releases measurement_busy in the main window. Emitting it here
            rather than only on success means a failed or stopped measurement no longer leaves the
            interface stuck on "devices are busy" until the software is restarted. """
            self.sendProgress.emit(100)

    def take_spectrum(self):
        self.spec = np.array(self.spectrometer.get_intensities())
        self.sendSpectrum.emit(self.wls, self.spec)

    def stop(self):
        self.terminate = True
        logger.info(time.strftime('%H:%M:%S') + ' Request Stop')


# Measurement to continuously view spectra
class ViewMeasurement(QtCore.QThread):
    # set used signal types, destination is set in main script
    sendSpectrum = QtCore.pyqtSignal(np.ndarray, np.ndarray)
    sendProgress = QtCore.pyqtSignal(float)
    sendClear = QtCore.pyqtSignal()

    def __init__(self, devices, parameter):
        super(ViewMeasurement, self).__init__()
        self.spectrometer = devices['spectrometer']
        self.wls = []  # preallocate wls array
        self.spec = []  # preallocate spec array
        self.terminate = False

    def run(self):
        try:
            while not self.terminate:  # check whether stopping measurement is called
                t = time.time()
                self.sendProgress.emit(50)
                self.wls = np.array(self.spectrometer.get_wavelength())
                self.spec = np.array(self.spectrometer.get_intensities())
                self.sendClear.emit()
                self.sendSpectrum.emit(self.wls, self.spec)

                # limit too fast acquistion for computation
                if time.time() - t < 0.02:
                    time.sleep(0.02)

            # Finish measurement when loop is terminated
            logger.info(time.strftime('%H:%M:%S') + ' Finished')
        except Exception:
            logger.exception('Continuous view failed')
        finally:
            self.sendProgress.emit(100)

    def stop(self):
        self.terminate = True
        logger.info(time.strftime('%H:%M:%S') + ' Request Stop')


# Measurement to continuously acquire spectra and concatenate in DataHandling
class RunMeasurement(QtCore.QThread):
    # set used signal types, destination is set in main script
    sendSpectrum = QtCore.pyqtSignal(np.ndarray, np.ndarray)
    sendProgress = QtCore.pyqtSignal(float)

    def __init__(self, devices, parameter):
        super(RunMeasurement, self).__init__()
        self.spectrometer = devices['spectrometer']
        self.wls = []  # preallocate wls array
        self.spec = []  # preallocate spec array
        self.terminate = False

    def run(self):
        logger.info(time.strftime('%H:%M:%S') + ' Begin continuous acquisition')
        try:
            while not self.terminate:  # loop runs until requested stop
                t1 = time.time()
                self.wls = np.array(self.spectrometer.get_wavelength())
                self.spec = np.array(self.spectrometer.get_intensities())

                # send data
                self.sendSpectrum.emit(self.wls, self.spec)
                progress = 50
                self.sendProgress.emit(progress)

                # limit too fast acquistion for computation
                if time.time() - t1 < 0.02:
                    time.sleep(0.02)
            logger.info(time.strftime('%H:%M:%S') + ' Finished')
        except Exception:
            logger.exception('Continuous acquisition failed')
        finally:
            self.sendProgress.emit(100)
        return

    #  initiate controlled stop by enableing terminate statement, that is frequently queried in run code
    def stop(self):
        self.terminate = True
        print(time.strftime('%H:%M:%S') + 'Request Stop')

class BackgroundMeasurement(QtCore.QThread):
    # set used signal types, destination is set in main script
    sendSpectrum = QtCore.pyqtSignal(np.ndarray, np.ndarray)
    sendProgress = QtCore.pyqtSignal(float)
    sendSave = QtCore.pyqtSignal(str, str)

    def __init__(self, devices, parameter, scans, filename, comments):
        super(BackgroundMeasurement, self).__init__()
        self.spectrometer = devices['spectrometer']
        self.wls = []  # preallocate wls array
        self.spec = []  # preallocate spec array
        self.summedspec = []
        self.scans = scans
        self.filename = filename[:filename.rfind('/') + 1] + 'Background'
        logger.info(filename[:filename.rfind('/') + 1] + 'Background')
        self.comments = comments
        self.terminate = False

    def run(self):
        try:
            if not self.terminate:  # check whether stopping measurement is called
                """ Wavelengths are read once, before the loop. They used to be assigned only inside
                it, so a background of a single scan emitted an empty array and broke the receiving
                slot. scans is clamped because its spin box declares no minimum and so allows 0,
                which also divided by zero below. """
                scans = max(int(self.scans), 1)
                self.wls = np.array(self.spectrometer.get_wavelength())
                self.summedspec = np.array(self.spectrometer.get_intensities())
                for i in range(scans - 1):
                    self.sendProgress.emit((i + 1) / scans * 100)
                    self.spec = np.array(self.spectrometer.get_intensities())
                    self.summedspec = self.summedspec + self.spec
                self.spec = self.summedspec / scans
                self.sendSpectrum.emit(self.wls, self.spec)
                self.sendSave.emit(self.filename, self.comments)
                logger.info(time.strftime('%H:%M:%S') + 'Background acquired')
        except Exception:
            logger.exception('Background acquisition failed')
        finally:
            self.sendProgress.emit(100)

    def stop(self):
        self.terminate = True
        print(time.strftime('%H:%M:%S') + ' Request Stop')

### Only needed for BF
class DelayStageMeasurement(QtCore.QThread):
    sendSpectrum = QtCore.pyqtSignal(np.ndarray, np.ndarray)  # Final averaged image (e.g., A_opt)
    sendProgress = QtCore.pyqtSignal(float)
    sendSave = QtCore.pyqtSignal(str, str)
    sendParameter = QtCore.pyqtSignal(str, float)

    def __init__(self, devices, delay_stage_scan_lineEdit,t_axis_value):
        super(DelayStageMeasurement, self).__init__()
        self.spectrometer = devices['spectrometer']
        self.wls = []  # preallocate wls array
        self.spec = []  # preallocate spec array
        line_components = [float(x) for x in re.split(':', delay_stage_scan_lineEdit)]
        self.delay_stage_scan_array =  np.arange(line_components[0], line_components[2] + line_components[1], line_components[1])
        if t_axis_value ==1:
            self.scan_axis = 'tau'
        elif t_axis_value ==2:
            self.scan_axis = 'T_pop'
        elif t_axis_value ==3:
            self.scan_axis = 't'
        elif t_axis_value ==4:
            self.scan_axis = 'target_position'
        elif t_axis_value == 5:
            self.scan_axis = 'TB_target_delay'
        print(f'Measure delay stage scan at axis {self.scan_axis} following delays:', self.delay_stage_scan_array)
        self.terminate = False

    def run(self):
        self.wls = np.array(self.spectrometer.get_wavelength())
        for i,t_value in enumerate(self.delay_stage_scan_array):
            if not self.terminate:  # check whether stopping measurement is called
                self.sendProgress.emit(i/len(self.delay_stage_scan_array)*100)
                self.sendParameter.emit(self.scan_axis, t_value)
                #time.sleep(0.5) # no feedback on when SCMP is set.
                self.spec = np.array(self.spectrometer.get_intensities())
                self.sendSpectrum.emit(self.wls, self.spec)
                print(time.strftime('%H:%M:%S') + f' Spectrum acquired for {self.scan_axis}= {t_value} fs')

        self.sendProgress.emit(100)
        print(time.strftime('%H:%M:%S') + ' Finished')
        return

    def stop(self):
        self.terminate = True
        print(time.strftime('%H:%M:%S') + ' Request Stop')

# Only needed for NOPA stability tracking Measurement to acquire spectra according to a time array defined by the user.
class TimeDependentMeasurement(QtCore.QThread):
    # set used signal types, destination is set in main script
    sendProgress = QtCore.pyqtSignal(float)
    sendParameter = QtCore.pyqtSignal(str, float)
    sendSpectrum = QtCore.pyqtSignal(np.ndarray, np.ndarray)

    def __init__(self, devices, parameter, timedep_lineEdit):
        super(TimeDependentMeasurement, self).__init__()
        self.spectrometer = devices['spectrometer']
        self.wls = []
        self.spec = []
        self.terminate = False
        self.t_curr_step = 0
        self.t0 = 0
        self.kinetic_interval = self.change_kinetic_interval(timedep_lineEdit)
        try:  # extract max time of measurement series to calculate progress
            self.max_time = float(re.findall('[0-9]+[.]', self.kinetic_interval[-1])[0])
        except:
            try:
                self.max_time = float(re.findall('[0-9]+[.]', self.kinetic_interval[-2])[0])
            except:
                self.max_time = float(self.kinetic_interval[-1][0])

    def run(self):
        print(time.strftime('%H:%M:%S') + 'Run Time Dependent Measurement')
        if hasattr(self.spectrometer, 'shutter'):
            self.spectrometer.start_acquisition()
        if not self.terminate:
            # get wls and start time
            self.wls = np.array(self.spectrometer.get_wavelength())
            self.t0 = time.time()

            # get commands from kinetic_interval
            for k in self.kinetic_interval:
                if not self.terminate:
                    for j in k:
                        if not self.terminate:
                            self.t_curr_step = j
                            self.spec = np.array(self.spectrometer.get_intensities())
                            self.sendSpectrum.emit(self.wls, self.spec)
                            self.sendProgress.emit(j / self.max_time * 100)
                            t3 = time.time()
                            wait_time = self.t0 + self.t_curr_step - t3

                            if wait_time > 0:
                                time.sleep(wait_time)
                            else:
                                print('Waiting time negative:' + str(wait_time))
                    else:
                        print('Unknown instance in kinetic interval')
        if hasattr(self.spectrometer, 'shutter'):
            self.spectrometer.stop_acquisition()
        self.sendProgress.emit(100)
        self.spectrometer.probe_trigger = False
        print(time.strftime('%H:%M:%S') + ' Finished')
        return

    def change_kinetic_interval(self,timedep_lineEdit):
        # generate timing array for time resolved measurement
        try:
            kinetic_interval = []
            txt = timedep_lineEdit
            for s in re.split(' ', txt):
                numbers = re.split(':', s)
                kinetic_interval.append(np.linspace(float(numbers[0]), float(numbers[2]), int(numbers[1])))
            print('Kinetic Interval: ' + str(kinetic_interval))
        except:
            kinetic_interval = 0
            print('Lecture of kinetic interval failed')
        return kinetic_interval

    def stop(self):
        self.terminate = True
        print(time.strftime('%H:%M:%S') + ' Request Stop')