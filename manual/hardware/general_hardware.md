# General hardware

This page holds information about the hardware design files held in the `/hardware` folder.

## 30mm window holder

This part is designed to be 3D printed in a pair and use to secure a 30 mm diamter flat windows into a SM2 tube. This was done to build a twin line to a beam line in a Montana cryostat. Spatiotemporal calibration can then be while the main line is being cooled. You can modify it to work with other window sizes by changing the values in the `dim` spreadsheet in the `cryostat_30mm_window_holder.FCSTD` file or print the `.stl` file directly.

## Grating assembly

The grating turret is composed of a kinematic mirror mount 

A part was designed to allow the mouting of standard optomechanics on a CVI 1200-20 rotation mount, effectively turning it into an accurate rotable baseplate. The part CAD is in `grating_rotation_mount.FCSTD` and can be 3D printed from the `grating_rotation_mount.stl` file. Print it with the nut side on the build plate and enable support from the baseplate. 

A 1 in wide groove allows for BA1S to slide in and out of the rotation center. When assembling it, flip the puck adapter on top of aa BA1S so that it is flush with the rotation stage and tighten the bottom retaining ring. This sets the level of the puck. Then, tighthen the top lens ring to maintain it in place.

To mount the CVI 1200-20 on the XRN25 stage, a part can be printed that fits both screws patterns. This part is found in `adapter_cvi1200_20_to_XRn25.FCStd` and `adapter_cvi1200_20_to_XRn25.stl`

