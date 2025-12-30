/*
  Arduino Remote Controller

  Control pins and LCD display remotely via serial commands.
*/

#include <LiquidCrystal.h>

LiquidCrystal lcd (12, 11, 5, 4, 3, 2);

// Setup function runs once when you press reset or power the board
void setup() {
  // Initialize output pins
  pinMode(13, OUTPUT);
  pinMode(8, OUTPUT);

  Serial.begin(9600);
  lcd.begin(16, 2);

  // Display default text
  lcd.setCursor(0, 0);
  lcd.print("Input Text:");
  lcd.setCursor(0, 1);
  lcd.print("                ");
}

// Loop function runs repeatedly
void loop() {
  // Check for serial commands from the backend
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim();

    if (command == "PIN13_ON") {
      digitalWrite(13, HIGH);
      Serial.println("PIN13:ON");
    } else if (command == "PIN13_OFF") {
      digitalWrite(13, LOW);
      Serial.println("PIN13:OFF");
    } else if (command == "PIN8_ON") {
      digitalWrite(8, HIGH);
      Serial.println("PIN8:ON");
    } else if (command == "PIN8_OFF") {
      digitalWrite(8, LOW);
      Serial.println("PIN8:OFF");
    } else if (command == "STATUS") {
      Serial.print("PIN13:");
      Serial.print(digitalRead(13) ? "ON" : "OFF");
      Serial.print(",PIN8:");
      Serial.println(digitalRead(8) ? "ON" : "OFF");
    } else if (command.startsWith("LCD:")) {
      // Handle LCD display commands
      // Format: LCD:line|text
      // Example: LCD:0|Hello World or LCD:1|Line 2 Text
      int pipeIndex = command.indexOf('|');
      if (pipeIndex > 0) {
        int line = command.substring(4, pipeIndex).toInt();
        String text = command.substring(pipeIndex + 1);

        // Ensure text is max 16 characters
        if (text.length() > 16) {
          text = text.substring(0, 16);
        }

        // Pad text to 16 characters
        while (text.length() < 16) {
          text += " ";
        }

        if (line == 0 || line == 1) {
          lcd.setCursor(0, line);
          lcd.print(text);
          Serial.println("LCD:OK");
        } else {
          Serial.println("LCD:ERROR_INVALID_LINE");
        }
      } else {
        Serial.println("LCD:ERROR_FORMAT");
      }
    }
  }

  delay(50);
}
