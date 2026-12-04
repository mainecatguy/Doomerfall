// Project:         Daggerfall Unity
// Copyright:       Copyright (C) 2009-2023 Daggerfall Workshop
// Web Site:        http://www.dfworkshop.net
// License:         MIT License (http://www.opensource.org/licenses/mit-license.php)
// Source Code:     https://github.com/Interkarma/daggerfall-unity
// Original Author: Gavin Clayton (interkarma@dfworkshop.net)
// Contributors:    
// 
// Notes:
//

using UnityEngine;
using System;
using System.IO;
using System.Collections;
using System.Collections.Generic;
using DaggerfallConnect;
using DaggerfallConnect.Arena2;
using DaggerfallWorkshop;
using DaggerfallWorkshop.Game.UserInterface;
using DaggerfallWorkshop.Game.Player;
using DaggerfallWorkshop.Localization;

namespace DaggerfallWorkshop.Game.UserInterfaceWindows
{
    /// <summary>
    /// Implements the select class window.
    /// </summary>
    public class CreateCharClassSelect : DaggerfallListPickerWindow
    {
        const int startClassDescriptionID = 2100;

        List<DFCareer> classList = new List<DFCareer>();
        DFCareer selectedClass;
        int selectedClassIndex = 0;
        DFCareer doomguy; // Doomerfall: null when not offered

        public DFCareer SelectedClass
        {
            get { return selectedClass; }
        }

        public CreateCharClassSelect(IUserInterfaceManager uiManager, DaggerfallBaseWindow previous = null)
            : base(uiManager, previous)
        {
        }

        protected override void Setup()
        {
            string careerName;
            base.Setup();

            // Read all CLASS*.CFG files and add to listbox
            string[] files = Directory.GetFiles(DaggerfallUnity.Instance.Arena2Path, "CLASS*.CFG");
            if (files != null && files.Length > 0)
            {
                for (int i = 0; i < files.Length - 1; i++)
                {
                    ClassFile classFile = new ClassFile(files[i]);
                    classList.Add(classFile.Career);
                    careerName = TextManager.Instance.GetLocalizedText(classFile.Career.Name);
                    listBox.AddItem(GrammarManager.grammarProcessor.ProcessGrammar(careerName));
                }
            }
            // Doomerfall: Doomguy, after the 18 and only in guns mode, kept out of classList (custom-class affinity reads it)
            if (DoomerfallClassCards.DoomguyOffered && classList.Count > DoomerfallClassCards.DoomguyBaseIndex)
            {
                doomguy = DoomerfallClassCards.MakeDoomguy(classList[DoomerfallClassCards.DoomguyBaseIndex]);
                listBox.AddItem(doomguy.Name);
            }
            // Last option is for creating custom classes
            listBox.AddItem(TextManager.Instance.GetLocalizedText("Custom"));

            OnItemPicked += DaggerfallClassSelectWindow_OnItemPicked;
        }

        void DaggerfallClassSelectWindow_OnItemPicked(int index, string className)
        {
            if (doomguy != null && index == classList.Count) // Doomerfall: Doomguy, with the Warrior's index for classic per-class data
            {
                selectedClass = doomguy;
                selectedClassIndex = DoomerfallClassCards.DoomguyBaseIndex;
                ConfirmClass(null, DoomerfallClassCards.DoomguyDescription);
            }
            else if (index == listBox.Count - 1) // "Custom" option selected
            {
                selectedClass = null;
                selectedClassIndex = -1;
                CloseWindow();
            } 
            else 
            {
                selectedClass = classList[index];
                selectedClass.Name = className; // Ensures any localized display names are assigned after selection from list
                selectedClassIndex = index;

                ConfirmClass(DaggerfallUnity.Instance.TextProvider.GetRSCTokens(startClassDescriptionID + index), null);
            }
        }

        // The class description and Yes/No confirmation, from RSC tokens or (Doomguy) plain rows.
        void ConfirmClass(TextFile.Token[] textTokens, string[] rows)
        {
            DaggerfallMessageBox messageBox = new DaggerfallMessageBox(uiManager, this);
            if (textTokens != null)
                messageBox.SetTextTokens(textTokens);
            else
                messageBox.SetText(rows);
            messageBox.AddButton(DaggerfallMessageBox.MessageBoxButtons.Yes);
            Button noButton = messageBox.AddButton(DaggerfallMessageBox.MessageBoxButtons.No);
            noButton.ClickSound = DaggerfallUI.Instance.GetAudioClip(SoundClips.ButtonClick);
            messageBox.OnButtonClick += ConfirmClassPopup_OnButtonClick;
            uiManager.PushWindow(messageBox);

            AudioClip clip = DaggerfallUnity.Instance.SoundReader.GetAudioClip(SoundClips.SelectClassDrums);
            DaggerfallUI.Instance.AudioSource.PlayOneShot(clip, DaggerfallUnity.Settings.SoundVolume);
        }

        void ConfirmClassPopup_OnButtonClick(DaggerfallMessageBox sender, DaggerfallMessageBox.MessageBoxButtons messageBoxButton)
        {
            if (messageBoxButton == DaggerfallMessageBox.MessageBoxButtons.Yes)
            {
                sender.CloseWindow();
                CloseWindow();
            }
            else if (messageBoxButton == DaggerfallMessageBox.MessageBoxButtons.No)
            {
                selectedClass = null;
                sender.CancelWindow();
            }
        }

        public int SelectedClassIndex
        {
            get { return selectedClassIndex; }
        }

        public List<DFCareer> ClassList
        {
            get { return classList; }
        }
    }
}