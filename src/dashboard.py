import util
import inout

WHITE=util.setcolor("white")
RED=util.setcolor("red")
YELLOW=util.setcolor("yellow")
PURPLE=util.setcolor("purple")
BLUE=util.setcolor("blue")
GREEN=util.setcolor("green")


def _visPedal(data, color):
    counter = 0.0

    #pedal position in "=" characters / 10
    parts = []
    while counter < data:
        parts.append("=")
        counter += 0.1

    #fill rest with spaces
    while counter < 1.0:
        parts.append(" ")
        counter += 0.1

    return WHITE + "[" + color + "".join(parts) + WHITE + "]"

def _steerRight(data):
    returnstring = _steer(data)

    #add right spaces
    while len(returnstring) < 10:
        returnstring = returnstring + " "

    #add middle
    returnstring = "          =" + returnstring

    return returnstring

def _steerLeft(data):
    returnstring = _steer(data)

    #add left spaces
    while len(returnstring) < 10:
        returnstring = " " + returnstring

    #add middle
    returnstring = returnstring + "="

    #fill rest with spaces
    return returnstring + "          "

def _steer(data):
    data = abs(data)
    returnstring = ""
    counter = 0.0

    while counter < data:
        returnstring = returnstring + "="
        counter = round(counter + 0.1, 1) #no need to stretch the indicator to twice the length. round to avoid 0.00000000000000001 errors

    return returnstring

def _visSteering(data):
    #TODO: shows one bar later to the left as to the right
    returnstring = "["

    if data > 0.0:
        returnstring = returnstring + _steerRight(data)

    elif data < 0.0: #left steer
        returnstring = returnstring + _steerLeft(data)

    elif data == 0.0: #no steering
        returnstring = returnstring + "          =          "

    return returnstring + "]"

def _visGear(packet):
    maxGears = packet["vehicle_gear_maximum"]
    currentGear = packet["vehicle_gear_index"]
    reverse = packet["vehicle_gear_index_reverse"]
    neutral = packet["vehicle_gear_index_neutral"]

    if currentGear == reverse:
        return "R"
    elif currentGear == neutral:
        return "N"
    else:
        return str(currentGear) + "/" + str(maxGears)

def _visRpm(packet):
    currentRpm = packet["vehicle_engine_rpm_current"]
    maxRpm = packet["vehicle_engine_rpm_max"]
    rpmPercent = packet["shiftlights_fraction"]

    returnstring = WHITE + "["

    counter = 0.0
    while counter < rpmPercent:
        if counter > 0.8:
            returnstring = returnstring + RED + "="
        elif counter > 0.6:
            returnstring = returnstring + YELLOW + "="
        else :
            returnstring = returnstring + "="

        counter = counter + 0.1

    #fill rest with space
    while counter < 1.0:
        returnstring = returnstring + " "
        counter = counter + 0.1

    return returnstring + WHITE + "]\t" + str(currentRpm) + "/" + str(maxRpm)

def _applyTempColor(temperature):
    #Highest brake temp i could force was like 600

    if temperature <= 0:
        return PURPLE
    elif temperature < 75:      #0-75
        return BLUE
    elif temperature < 250:     #75 - 250
        return GREEN
    elif temperature < 400:     #250 -400
        return YELLOW
    elif temperature > 400:     #400 - inf
        return RED
    else:
        return ""

def _visBrakeTemp(packet):
    fr = packet["vehicle_brake_temperature_fr"]
    fl = packet["vehicle_brake_temperature_fl"]
    br = packet["vehicle_brake_temperature_br"]
    bl = packet["vehicle_brake_temperature_bl"]

    frColor = _applyTempColor(fr)
    flColor = _applyTempColor(fl)
    brColor = _applyTempColor(br)
    blColor = _applyTempColor(bl)

    returnstring = "FL [" + flColor + "||" + WHITE +"] " + str(fl) + "\t FR [" + frColor + "||" + WHITE + "] " + str(fr) + "\n"
    returnstring = returnstring + "\t\t\tRL [" + blColor + "||" + WHITE + "] " + str(bl) + "\t RR [" + brColor + "||" + WHITE + "] " + str(br)

    return returnstring

def _visTireState(packet):
    fr = packet["vehicle_tyre_state_fr"]
    fl = packet["vehicle_tyre_state_fl"]
    br = packet["vehicle_tyre_state_br"]
    bl = packet["vehicle_tyre_state_bl"]

    statusFr = util.resolveId(fr, "vehicle_tyre_state")
    statusFl = util.resolveId(fl, "vehicle_tyre_state")
    statusBr = util.resolveId(br, "vehicle_tyre_state")
    statusBl = util.resolveId(bl, "vehicle_tyre_state")

    frColor = _applyTireStatusColor(statusFr)
    flColor = _applyTireStatusColor(statusFl)
    brColor = _applyTireStatusColor(statusBr)
    blColor = _applyTireStatusColor(statusBl)

    returnstring = "FL [" + flColor + statusFl + WHITE +"]\t FR [" + frColor + statusFr + WHITE + "]\n"
    returnstring = returnstring + "\t\tRL [" + blColor + statusBl + WHITE + "]\t RR [" + brColor + statusBr + WHITE + "]"

    return returnstring

def _applyTireStatusColor(status):
    if status == "undamaged":
        return GREEN
    elif status == "punctured":
        return YELLOW
    elif status == "burst":
        return RED

    #shouldnt happen
    return WHITE

timesAtPercent = {} #field to record percentwise time for later diff.
timesAtPercent_Compatibility = {} # <- two digit precision
def updateTimesAtPercent(packet):
    global timesAtPercent
    global timesAtPercent_Compatibility
    percent = str(packet["stage_progress"])
    percent_Compatibility = str(packet["stage_progress_compatibility"])

    currenttime = packet["stage_current_time"]
    
    if percent not in timesAtPercent:
        timesAtPercent[percent] = currenttime
    if percent_Compatibility not in timesAtPercent_Compatibility:
        timesAtPercent_Compatibility[percent_Compatibility] = currenttime


def getStageProgressByTimeComparison_Compatibility(comparisonCar, comparisonClass, comparisonOverall, pb, packet):
    #backward compatibility: if the existing data from the database has two digit precision for the recorded times,
    #adjust our own value to correctly match the key in the key:value pairing.
    #two digit precision was not satisfying so it was increased to 3.

    #since the old data was recorded with round(stage_progress, 2) 0.051 would already be 0.1, greatly mismatching
    #the time at which comparisons are calculated. while rounding it again here could be an option, i dont want to risk
    #rounding up to a time or percentage that we have not reached on stage yet, causing the program to crash.
    #instead i keep stage_progress_compatibility as well as timesAtPercent_compatibility just for display purposes.

    global timesAtPercent_Compatibility
    percent_compatibility = str(packet["stage_progress_compatibility"])

    if percent_compatibility in timesAtPercent_Compatibility:
    
        currentRunTimeAtPercent_compatibility = float(timesAtPercent_Compatibility[percent_compatibility])

        if comparisonCar == "":
            pbPercentCar = pb["pbTimesAtPercentCar"]
            if percent_compatibility in pbPercentCar:
                comparisonCar = currentRunTimeAtPercent_compatibility - float(pbPercentCar[percent_compatibility])

        if comparisonClass == "":
            pbPercentClass = pb["pbTimesAtPercentClass"]
            if percent_compatibility in pbPercentClass:
                comparisonClass = currentRunTimeAtPercent_compatibility - float(pbPercentClass[percent_compatibility])

        if comparisonOverall == "":
            pbPercentOverall = pb["pbTimesAtPercentOverall"]
            if percent_compatibility in pbPercentOverall:
                comparisonOverall = currentRunTimeAtPercent_compatibility - float(pbPercentOverall[percent_compatibility])

    return comparisonCar, comparisonClass, comparisonOverall

def getStageProgressByTimeComparison(packet, pb):
    global timesAtPercent
    percent = str(packet["stage_progress"])

    comparisonCar = ""
    comparisonClass = ""
    comparisonOverall = ""

    pbPercentCar = pb["pbTimesAtPercentCar"]
    carPrecision = util.get_pbPercentPrecision(pbPercentCar)
    pbPercentClass = pb["pbTimesAtPercentClass"]
    classPrecision = util.get_pbPercentPrecision(pbPercentClass)
    pbPercentOverall = pb["pbTimesAtPercentOverall"]
    overallPrecision = util.get_pbPercentPrecision(pbPercentOverall)

    if percent in timesAtPercent: #check if the current stage position already has been recorded in the active run tracking.
        currentRunTimeAtPercent = float(timesAtPercent[percent])

        if carPrecision == 3 and percent in pbPercentCar:
            comparisonCar = currentRunTimeAtPercent - float(pbPercentCar[percent])

        if classPrecision == 3 and percent in pbPercentClass:
            comparisonClass = currentRunTimeAtPercent - float(pbPercentClass[percent])

        if overallPrecision == 3 and percent in pbPercentOverall:
            comparisonOverall = currentRunTimeAtPercent - float(pbPercentOverall[percent])

    if comparisonCar == "" or comparisonClass == "" or comparisonOverall == "":
        comparisonCar, comparisonClass, comparisonOverall = getStageProgressByTimeComparison_Compatibility(comparisonCar, comparisonClass, comparisonOverall, pb, packet)

    if comparisonCar != "":
        value = util.addTrailingDigit(str(round(comparisonCar,3)))
        comparisonCar = RED + value + WHITE if comparisonCar > 0 else GREEN + value + WHITE
    if comparisonClass != "":
        value = util.addTrailingDigit(str(round(comparisonClass,3)))
        comparisonClass = RED + value + WHITE if comparisonClass > 0 else GREEN + value + WHITE
    if comparisonOverall != "":
        value = util.addTrailingDigit(str(round(comparisonOverall,3)))
        comparisonOverall = RED + value + WHITE if comparisonOverall > 0 else GREEN + value + WHITE

    return comparisonCar, comparisonClass, comparisonOverall


def _pickCharToDraw(dp, oldDp):
    chars = {
        "throttle": "_",
        "brake": "_"
    }

    if not oldDp:
        return chars

    for key in ("throttle", "brake"):
        current = dp[key]
        previous = oldDp[key]

        if current != 0 and current != 10: #dont depict rising if max already reached this tick
            if current < previous:
                chars[key] = "/"
            elif current > previous:
                chars[key] = "\\"


    return chars

renderedHisto = [] #a list of "cells" containing [color modifier + character + color resetter].
lastDatapointDrawn = {}
def _visHisto(throttle, brake):
    global renderedHisto
    global lastDatapointDrawn

    height = 11 #11 so WOT (10) will not out of bounds
    width = 30 #equal to age
    if inout.toggleAccelerometer == 0:
        width = 90

    #initialize or clear when changing width due to accelerometer toggle
    if not renderedHisto or len(renderedHisto[0]) > width:
        renderedHisto = [[] for _ in range(height)]

    # Append a new blank column to every row to ensure the line scans in sync for each row
    for row in renderedHisto:
        row.append(" ")

    # make sure the rendered histo does not get too long.
    if len(renderedHisto[0]) > width:
        for row in renderedHisto:
            row.pop(0) #pops out an entie "cell", so includes the color modifiers

    currentDataPoint = {
        "throttle" : 10 - round(throttle *10), #value comes as 0.0 - 1.0
        "brake" : 10 - round(brake * 10)
    }

    dpT = currentDataPoint["throttle"]
    dpB = currentDataPoint["brake"]
    column = len(renderedHisto[0]) - 1

    # Fill gaps between consecutive throttle/brake values
    # happens before rewrite, so that if current column is determined to be a "|", it will be overwritten
    # with actual input / \ or _.
    # directly modifies the graph
    if lastDatapointDrawn:
        _fillVerticalGap(lastDatapointDrawn["throttle"], dpT, column, GREEN)
        _fillVerticalGap(lastDatapointDrawn["brake"], dpB, column, RED)

    charToDraw = _pickCharToDraw(currentDataPoint, lastDatapointDrawn)

    # idk why x and y flipped but it works lol.
    # construct and write teh "cells" to the end of the histo
    renderedHisto[dpT][column] = GREEN + charToDraw["throttle"] + WHITE
    renderedHisto[dpB][column] = RED + charToDraw["brake"] + WHITE

    # directly modify the graph to check previous points for /_ transition and smooth them.
    _correctGraphTransition(renderedHisto)

    # Store current datapoint for the next frame. not redrawn, only for decisionmaking
    lastDatapointDrawn = currentDataPoint.copy()

    #build return, the graph is finished here.
    returnstring = ""
    for rowcounter, row in enumerate(renderedHisto):
        rowString = util.listToString(row, False)

        if rowcounter == 0:
            returnstring = returnstring + rowString
        else:
            returnstring = returnstring + "\t\t" + rowString
        returnstring = returnstring + "\n"
        rowcounter += 1

    return returnstring

def _correctGraphTransition(graph):
    # post process the graph to convert transitions from
    #  /_____
    # /
    #/
    # to
    #  _______
    # /
    #/
    # this scans left to right instead of right to left (like the live timeline would)
    height = len(graph)

    for y, row in enumerate(graph):
        for x in range(len(row) - 1):

            #flatten the top
            if row[x] == GREEN + "/" + WHITE and row[x + 1] == GREEN + "_" + WHITE:
                row[x] = GREEN + "_" + WHITE

                # then move rising flank down-left, unless already a vertical connector
                if y + 1 < height and x > 0:
                    if graph[y + 1][x - 1] != GREEN + "|" + WHITE and graph[y + 1][x] != GREEN + "|" + WHITE:
                        graph[y + 1][x - 1] = GREEN + "/" + WHITE

            elif row[x] == RED + "/" + WHITE and row[x + 1] == RED + "_" + WHITE:
                row[x] = RED + "_" + WHITE

                if y + 1 < height and x > 0:
                    if graph[y + 1][x - 1] != RED + "|" + WHITE and graph[y + 1][x] != RED + "|" + WHITE:
                        graph[y + 1][x - 1] = RED + "/" + WHITE

def _fillVerticalGap(previousY, currentY, x, color):
    if previousY is None:
        return

    difference = currentY - previousY
    if abs(difference) <= 1:
        return

    step = 1 if difference > 0 else -1
    for y in range(previousY + step, currentY, step):
        renderedHisto[y][x] = color + "|" + WHITE

previousAccel = []
maxGfw = 0
maxGsw = 0
def _visAccel(fw, sw, resetMaxG):

    width = 30
    height = 10

    graph = [["." for x in range(width)] for y in range(height)] # draw empty graph

    #draw trail
    global previousAccel
    for point in previousAccel:
        graph[point["fw"]][point["sw"]] = "-"

    centerFw = round(height / 2)
    centerSw = round(width /2)

    adjustFw = round(fw / 9.81, 1) #these are m/s² so convert to g
    adjustSw = round(sw / 9.81, 1)

    #offset from center and pronounce visualisation.
    #pronounce sw a lot more, since the graph is 3:1 stretched
    newFw = centerFw + round(adjustFw * 2)
    newSw = centerSw + round(adjustSw * 6)

    #cap the values
    newFw = newFw if newFw < height else (height -1)
    newSw = newSw if newSw < width else (width -1)
    newFw = newFw if newFw > 0 else 0
    newSw = newSw if newSw > 0 else 0

    #print("[newFw][newSw] = [" + str(newFw) + "][" + str(newSw) + "]")
    graph[newFw][newSw] = "+"

    global maxGfw
    global maxGsw

    if(resetMaxG == 0):
        #stagedistance is 0 so reset the maxcounter for restarts
        maxGfw = 0
        maxGsw = 0

    if abs(adjustFw) > abs(maxGfw):
        maxGfw = adjustFw

    if abs(adjustSw) > abs(maxGsw):
        maxGsw = adjustSw

    returnstring = "Fw: " + str(adjustFw) + "g (max: " + str(maxGfw) + ") Sw: " + str(adjustSw) + "g (max: " + str(maxGsw) + ")\t\n"
    for row in graph:
        returnstring = returnstring + "\t\t" + util.listToString(row, False)
        returnstring = returnstring + "\n"

    datapoint = {
        "fw" : newFw,
        "sw" : newSw
    }

    previousAccel.append(datapoint)
    if len(previousAccel) >= 8: #8~looks okay
        previousAccel.pop(0)
        newHist = []
        for entry in previousAccel:
            newHist.append(entry)
        previousAccel = newHist

    return returnstring

distanceAtFinish = 0
def visualizePacket(packet, fancy, menustr=None):
    global distanceAtFinish
    global timesAtPercent
    global timesAtPercent_Compatibility

    updateTimesAtPercent(packet)

    printstring = ""

    #TODO could do science with diff setting vs cp (contact patch) speed
    car = ""
    manufacturer = ""
    carclass = ""
    location = ""
    stage = ""
    gamemode = ""

    if "vehicle_id" in packet:
        car = util.resolveId(packet["vehicle_id"], "vehicles")

    if "location_id" in packet:
        location = util.resolveId(packet["location_id"], "locations")

    if "route_id" in packet:
        stage = util.resolveId(packet["route_id"], "routes")

    if "game_mode" in packet:
        gamemode = util.cleanGamemode(util.resolveId(packet["game_mode"], "game_mode"))

    if "vehicle_class_id" in packet:
        carclass = util.resolveId(packet["vehicle_class_id"], "vehicle_classes", shorten=True)

    pb = inout.getPB(packet)
    pbCar = pb["pbCar"]
    pbClass = pb["pbClass"]
    pbOverall = pb["pbOverall"]

    pbDistance = ""

    pbsplitsCar = util.parse_stringarray_of_floats(pb["splitsCar"])
    pbsplitsClass = util.parse_stringarray_of_floats(pb["splitsClass"])
    pbsplitsOverall = util.parse_stringarray_of_floats(pb["splitsOverall"])
    overallClass = util.shortenClass(pb["overallClass"])

    comparisonCar, comparisonClass, comparisonOverall = getStageProgressByTimeComparison(packet, pb)
    if comparisonCar != "":
        comparisonCar = " (" + comparisonCar + ")"
    if comparisonClass != "":
        comparisonClass = " (" + comparisonClass + ")"
    if comparisonOverall != "":
        comparisonOverall = " (" + comparisonOverall + ")"

    splitsCurrent = packet["splits"]
    splitsUpdatedAt = packet["splits_updated_at"]

    if car != "" or location != "" or stage != "" or gamemode != "":
        printstring = printstring + car + " (" + carclass + ") | " + location + " " + stage +  " | " + gamemode + "\n"

    stagetime = packet["stage_current_time"]
    secondsPastSplit = stagetime - splitsUpdatedAt
    if splitsCurrent != [] and secondsPastSplit < 5 and stagetime > 5: #game keeps previous split field filled from old runs, dont show that after we just set off from the startline

        splitsumCurrent = 0
        splitsumPbCar = 0
        splitsumPbClass = 0
        splitsumPbOverall = 0

        splitcount = 0
        for currentSplitsEntry in splitsCurrent:
            #loop limited to the amount of splits the player has already driven in the current run.

            splitsumCurrent = splitsumCurrent + currentSplitsEntry

            if len(pbsplitsCar) >= (splitcount +1):
                splitsumPbCar = splitsumPbCar + pbsplitsCar[splitcount]

            if len(pbsplitsClass) >= (splitcount +1):
                splitsumPbClass = splitsumPbClass + pbsplitsClass[splitcount]

            if len(pbsplitsOverall) >= (splitcount +1):
                splitsumPbOverall = splitsumPbOverall + pbsplitsOverall[splitcount]

            splitcount = splitcount + 1

        status = packet["stage_result_status"]
        shakedown = packet["stage_shakedown"]
        gamemodeName = util.resolveId(gamemode, "game_mode")
        if util.resolveId(status, "stage_result_status") == "finished" and shakedown == False and gamemodeName != "test_drive" and gamemodeName != "rally_school":
            #Code runs only when stage is finished.
            #If the pb has no splits, use the full recorded time at stage end, since sum of all splits = final time

            pbraw = pb["pbCarRaw"]
            classraw = pb["pbClassRaw"]
            overallraw = pb["pbOverallRaw"]

            if "pbDistance" in pb:
                pbDistance = pb["pbDistance"]

            if distanceAtFinish == 0:
                distanceAtFinish = packet["stage_current_distance"]

            if splitsumPbCar == 0:
                splitsumPbCar = pbraw if pbraw != "" else 0
            if splitsumPbClass == 0:
                splitsumPbClass = classraw if classraw != "" else 0
            if splitsumPbOverall == 0:
                splitsumPbOverall = overallraw if overallraw != "" else 0

        diffCar = round(splitsumCurrent - splitsumPbCar, 3)
        diffClass = round(splitsumCurrent - splitsumPbClass, 3)
        diffOverall = round(splitsumCurrent - splitsumPbOverall, 3)

        colorCar = RED + "+" if diffCar > 0 else GREEN
        colorClass = RED + "+" if diffClass > 0 else GREEN
        colorOverall = RED + "+" if diffOverall > 0 else GREEN

        printCar = ""
        if splitsumPbCar == 0:
            printCar = YELLOW + " -- " + WHITE
        else:
            printCar = colorCar + str(diffCar) + WHITE

        printClass = ""
        if splitsumPbClass == 0:
            printClass = YELLOW + " -- " + WHITE
        else:
            printClass = colorClass + str(diffClass) + WHITE

        printOverall = ""
        if splitsumPbOverall == 0:
            printOverall = YELLOW + " -- " + WHITE
        else:
            printOverall = colorOverall + str(diffOverall) + WHITE

        printstring = printstring + "PB Car: " + printCar + comparisonCar + " | Class: " + printClass + comparisonClass + " | Overall (" + overallClass + "): " + printOverall + comparisonOverall + "\n"
    else:
        printstring = printstring + "PB Car: " + pbCar + comparisonCar + " | Class: " + pbClass + comparisonClass + " | Overall (" + overallClass + "): " + pbOverall + comparisonOverall + "\n"

    #printstring = printstring + "percent: " + str(packet["stage_progress"]) + " | compatibility: " + str(packet["stage_progress_compatibility"]) + " | precision of overall dataset: " + str(util.get_pbPercentPrecision(pb["pbTimesAtPercentOverall"])) + "\n"
    printstring = printstring + "\n"

    if "vehicle_throttle" in packet:
        printstring = printstring + ">>>   Throttle:\t\t" + _visPedal(packet["vehicle_throttle"], GREEN) + "\t"

    if "vehicle_brake" in packet:
        printstring = printstring + ">>>   Brake:\t\t" + _visPedal(packet["vehicle_brake"], RED) + "\n"

    if "vehicle_clutch" in packet:
        printstring = printstring + ">>>   Clutch:\t\t" + _visPedal(packet["vehicle_clutch"], WHITE) + "\t"

    if "vehicle_handbrake" in packet:
        printstring = printstring + ">>>   Handbrake:\t" + _visPedal(packet["vehicle_handbrake"], RED) + "\n"

    if "stage_current_distance" in packet and "stage_length" in packet:

        #reset at stage starts
        #this is also why the timesAt progress keeps overwriting the 0.0 value until we reach 0.001 but idk thats fine.
        if packet["stage_current_distance"] == 0:
            distanceAtFinish = 0
            timesAtPercent = {}
            timesAtPercent_Compatibility = {}

        distance = str(util.mToKm(packet["stage_current_distance"])) + "/" + str(util.mToKm(packet["stage_length"])) + " km\t"
        if pbDistance != "":
            distance = distanceAtFinish - int(pbDistance)
            if distance < 0:
                distance = GREEN + str(distance) + WHITE
            elif distance > 0:
                distance = RED + str(distance) + WHITE
            else:
                distance = YELLOW + str(distance) + WHITE

            distance = distance + " m\t\t"

        printstring = printstring + ">>>   Distance:\t\t" + distance


    if "vehicle_steering" in packet:
        printstring = printstring + ">>>   Steering:\t\t" + _visSteering(packet["vehicle_steering"]) + "\n"

    if "vehicle_gear_maximum" in packet and "vehicle_gear_index" in packet and "vehicle_gear_index_reverse" in packet and "vehicle_gear_index_neutral" in packet:
        printstring = printstring + ">>>   Gear:\t\t" + _visGear(packet) + "\t\t"

    if "vehicle_engine_rpm_current" in packet and "vehicle_engine_rpm_max" in packet and "shiftlights_fraction" in packet:
        printstring = printstring + ">>>   RPM:\t\t" + _visRpm(packet) + "\n"

    if "vehicle_transmission_speed" in packet and "vehicle_speed" in packet:
        transspeed = packet["vehicle_transmission_speed"]
        gpsspeed = packet["vehicle_speed"]

        slip = ""
        if transspeed > gpsspeed * 1.25: #should roughly take care of the losses. but gets unreliable at high speed
            slip = PURPLE + "**SLIP**"+ WHITE
        elif transspeed < gpsspeed * 0.5:
            slip = PURPLE + "**LOCKUP**"+ WHITE

        if packet["vehicle_speed"] >= 100:
            printstring = printstring + ">>>   Gps Speed:\t" + str(packet["vehicle_speed"]) + " Km/h\t" #otherwise it pops to the right when we go over 100.
        else:
            printstring = printstring + ">>>   Gps Speed:\t" + str(packet["vehicle_speed"]) + " Km/h\t\t"

        printstring = printstring + ">>>   Trans Speed:\t" + str(packet["vehicle_transmission_speed"]) + " Km/h  " + slip + "\n"


    tireString = ""
    if "vehicle_tyre_state_bl" in packet and "vehicle_tyre_state_br" in packet and "vehicle_tyre_state_fl" in packet and "vehicle_tyre_state_fr" in packet:
        tireString = "Tire status:\t" + _visTireState(packet)

    brakeString = ""
    if "vehicle_brake_temperature_bl" in packet and "vehicle_brake_temperature_br" in packet and "vehicle_brake_temperature_fl" in packet and "vehicle_brake_temperature_fr" in packet:
        brakeString = ">>>   Brake Temp:\t" + _visBrakeTemp(packet)

    printstring = printstring + util.drawSideBySide(brakeString, tireString) + "\n"

    printstring = printstring + ">>>   Press (T) to toggle accelerometer\n"
    histoString = ""
    if fancy and "vehicle_throttle" in packet and "vehicle_brake" in packet:
        histoString = ">>>   Histo:\t" + _visHisto(packet["vehicle_throttle"], packet["vehicle_brake"]) #no newline as it comes from the graph already

    accelstring = ""
    if inout.toggleAccelerometer == 1 and fancy and "vehicle_acceleration_x" in packet and "vehicle_acceleration_z" in packet: #y is up down

        reset = 1
        if "stage_current_distance" in packet:
            reset = packet["stage_current_distance"] #reset max g logger on restart, default: never reset

        accelstring = ">>>   Accel:\t" + _visAccel(packet["vehicle_acceleration_z"], packet["vehicle_acceleration_x"], reset) + "\n"

    if histoString != "" or accelstring != "":
        printstring = printstring + util.drawSideBySide(histoString, accelstring)

    if menustr != None:
        printstring = menustr + "\n" + printstring


    print(printstring)